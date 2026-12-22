"""The voice version of an agent, built with Pipecat (Chapters 9 to 15).

make_bot() returns a function called `bot`. Pipecat's development runner
looks for a function with that exact name, starts a small web server at
http://localhost:7860, and calls bot() each time you press Connect in the
browser. Chapter 9 explains every line of this pipeline.
"""
import os
import re

from shared import config


def openai_tools_to_pipecat(tools: list):
    from pipecat.adapters.llm.schemas.function_schema import FunctionSchema
    from pipecat.adapters.llm.schemas.tools_schema import ToolsSchema
    schemas = [FunctionSchema(
        name=t["function"]["name"],
        description=t["function"]["description"],
        properties=t["function"]["parameters"]["properties"],
        required=t["function"]["parameters"]["required"],
    ) for t in tools]
    return ToolsSchema(standard_tools=schemas)


LONG_NUMBER = re.compile(r"(?:\d[ -]?){12,19}")      # card (13-19 digits) or Aadhaar (12)


def make_redactor():
    """A small pipeline step that removes card or ID numbers from what the
    caller said, before the brain sees it (Chapter 12)."""
    from pipecat.frames.frames import InterimTranscriptionFrame, TranscriptionFrame
    from pipecat.processors.frame_processor import FrameProcessor

    class RedactNumbers(FrameProcessor):
        async def process_frame(self, frame, direction):
            await super().process_frame(frame, direction)
            if isinstance(frame, (TranscriptionFrame, InterimTranscriptionFrame)):
                frame.text = LONG_NUMBER.sub("[number removed]", frame.text)
            await self.push_frame(frame, direction)

    return RedactNumbers()


def make_tool_runner(function):
    """Wrap one of our Python tools so Pipecat can call it during a voice call."""
    async def run_tool(params):
        arguments = dict(params.arguments)
        if getattr(function, "needs_history", False):     # safety checks (Chapter 12)
            arguments["history"] = params.context.get_messages()
        try:
            result = function(**arguments)
        except (TypeError, ValueError) as error:          # the brain sent wrong arguments
            result = {"ok": False, "error": f"Bad arguments: {error}"}
        await params.result_callback(result)
    return run_tool


def make_bot(system_prompt: str, greeting: str, tools: list | None = None,
             handlers: dict | None = None, on_end=None):
    async def bot(runner_args):
        from pipecat.frames.frames import TTSSpeakFrame
        from pipecat.pipeline.pipeline import Pipeline
        from pipecat.workers.runner import WorkerRunner
        from pipecat.pipeline.worker import PipelineParams, PipelineWorker
        from pipecat.processors.aggregators.llm_context import LLMContext
        from pipecat.processors.aggregators.llm_response_universal import (
            LLMContextAggregatorPair, LLMUserAggregatorParams)
        from pipecat.runner.utils import create_transport
        from pipecat.services.sarvam.llm import SarvamLLMService
        from pipecat.services.sarvam.stt import SarvamRealtimeSTTService
        from pipecat.services.sarvam.tts import SarvamTTSService
        from pipecat.turns.user_start import ExternalUserTurnStartStrategy
        from pipecat.turns.user_stop import ExternalUserTurnStopStrategy
        from pipecat.turns.user_turn_strategies import UserTurnStrategies

        rate = int(os.getenv("AUDIO_RATE", "16000"))   # 8000 for phone lines (Chapter 14)
        key = config.api_key()

        transport = await create_transport(runner_args)
        stt = SarvamRealtimeSTTService(           # ears; Sarvam also detects when you stop talking
            api_key=key, endpointing="vad", sample_rate=rate,
            settings=SarvamRealtimeSTTService.Settings(
                model="saaras:v4", language=config.LANGUAGE, mode="transcribe"),
        )
        llm = SarvamLLMService(                   # brain
            api_key=key,
            settings=SarvamLLMService.Settings(
                model=config.LLM_MODEL, reasoning_effort="none", temperature=0.2),
        )
        tts = SarvamTTSService(                   # mouth
            api_key=key, sample_rate=rate,
            settings=SarvamTTSService.Settings(
                model=config.TTS_MODEL, voice=config.TTS_VOICE, language=config.LANGUAGE),
        )

        for name, function in (handlers or {}).items():   # hands
            llm.register_function(name, make_tool_runner(function))

        messages = [{"role": "system", "content": system_prompt},
                    {"role": "assistant", "content": greeting}]
        if tools:
            context = LLMContext(messages, tools=openai_tools_to_pipecat(tools))
        else:
            context = LLMContext(messages)
        aggregators = LLMContextAggregatorPair(
            context,
            user_params=LLMUserAggregatorParams(
                user_turn_strategies=UserTurnStrategies(
                    start=[ExternalUserTurnStartStrategy()],          # caller can interrupt
                    stop=[ExternalUserTurnStopStrategy(timeout=0.2)],
                ),
                user_turn_stop_timeout=3.0,
            ),
        )

        pipeline = Pipeline([
            transport.input(),        # microphone audio from the browser
            stt,                      # speech -> text
            make_redactor(),          # remove card or ID numbers (Chapter 12)
            aggregators.user(),       # add the caller's words to the conversation
            llm,                      # think, maybe call a tool
            tts,                      # text -> speech
            transport.output(),       # speech back to the browser
            aggregators.assistant(),  # add the agent's words to the conversation
        ])
        worker = PipelineWorker(pipeline, params=PipelineParams(enable_metrics=True))

        @transport.event_handler("on_client_connected")
        async def on_connected(transport, client):
            await worker.queue_frames([TTSSpeakFrame(greeting)])

        @transport.event_handler("on_client_disconnected")
        async def on_disconnected(transport, client):
            if on_end:                                   # e.g. save memory (Chapter 11)
                try:
                    on_end(context.get_messages())
                except Exception as error:               # never crash while hanging up
                    print(f"(on_end) could not finish: {error}")
            await worker.cancel()

        runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
        runner.add_workers(worker)
        await runner.run()

    return bot


def start_voice_server() -> None:
    """Start Pipecat's development runner (browser test room)."""
    import sys
    if config.use_mock():
        print("Voice mode needs a real SARVAM_API_KEY in your .env file. "
              "Practice mode only works in the terminal.")
        sys.exit(1)
    for flag in ("--voice", "--mock"):
        while flag in sys.argv:
            sys.argv.remove(flag)
    from loguru import logger
    logger.remove()
    logger.add(sys.stderr, level="INFO")      # hide Pipecat's step-by-step debug lines
    from pipecat.runner.run import main
    if "-t" in sys.argv or "--transport" in sys.argv:
        print("Phone mode: keep this window open. Calls arrive through your tunnel (Chapter 14).")
    else:
        print("Open http://localhost:7860 in Chrome, press Connect, and allow the microphone.")
    main()
