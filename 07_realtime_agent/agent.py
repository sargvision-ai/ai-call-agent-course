"""Chapter 9: a real-time voice agent you talk to in the browser.

    python 07_realtime_agent/agent.py
    then open http://localhost:7860 in Chrome, press Connect, allow the microphone.

    python 07_realtime_agent/agent.py --check   (builds the pipeline without connecting)

This file needs a real SARVAM_API_KEY. It uses Pipecat, a free open-source
framework, and Pipecat's built-in test room. No phone number is needed.
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from shared import config                                   # noqa: E402

sys.path.insert(0, str(config.COURSE_DIR / "04_llm_chat"))
from chat import GREETING, SYSTEM_PROMPT                     # noqa: E402

from loguru import logger                                               # noqa: E402

logger.remove()                                       # show only useful messages,
logger.add(sys.stderr, level="INFO")                  # not every internal step

from pipecat.frames.frames import TTSSpeakFrame                          # noqa: E402
from pipecat.pipeline.pipeline import Pipeline                           # noqa: E402
from pipecat.workers.runner import WorkerRunner                       # noqa: E402
from pipecat.pipeline.worker import PipelineParams, PipelineWorker       # noqa: E402
from pipecat.processors.aggregators.llm_context import LLMContext       # noqa: E402
from pipecat.processors.aggregators.llm_response_universal import (     # noqa: E402
    LLMContextAggregatorPair, LLMUserAggregatorParams)
from pipecat.runner.utils import create_transport                       # noqa: E402
from pipecat.services.sarvam.llm import SarvamLLMService                 # noqa: E402
from pipecat.services.sarvam.stt import SarvamRealtimeSTTService         # noqa: E402
from pipecat.services.sarvam.tts import SarvamTTSService                 # noqa: E402
from pipecat.turns.user_start import ExternalUserTurnStartStrategy       # noqa: E402
from pipecat.turns.user_stop import ExternalUserTurnStopStrategy         # noqa: E402
from pipecat.turns.user_turn_strategies import UserTurnStrategies        # noqa: E402

RATE = int(os.getenv("AUDIO_RATE", "16000"))


def build_services():
    key = config.api_key()
    # Ears. endpointing="vad" means Sarvam listens for silence and tells us
    # when you have finished speaking (VAD = voice activity detection).
    stt = SarvamRealtimeSTTService(
        api_key=key, endpointing="vad", sample_rate=RATE,
        settings=SarvamRealtimeSTTService.Settings(
            model="saaras:v4", language=config.LANGUAGE, mode="transcribe"),
    )
    # Brain. reasoning_effort="none" skips slow "thinking" for faster replies.
    llm = SarvamLLMService(
        api_key=key,
        settings=SarvamLLMService.Settings(
            model=config.LLM_MODEL, reasoning_effort="none", temperature=0.2),
    )
    # Mouth.
    tts = SarvamTTSService(
        api_key=key, sample_rate=RATE,
        settings=SarvamTTSService.Settings(
            model=config.TTS_MODEL, voice=config.TTS_VOICE, language=config.LANGUAGE),
    )
    return stt, llm, tts


def build_memory():
    context = LLMContext([{"role": "system", "content": SYSTEM_PROMPT},
                          {"role": "assistant", "content": GREETING}])
    aggregators = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            user_turn_strategies=UserTurnStrategies(
                start=[ExternalUserTurnStartStrategy()],      # you may interrupt (barge-in)
                stop=[ExternalUserTurnStopStrategy(timeout=0.2)],
            ),
            user_turn_stop_timeout=3.0,
        ),
    )
    return aggregators


async def bot(runner_args):
    """Pipecat calls this each time someone presses Connect."""
    transport = await create_transport(runner_args)
    stt, llm, tts = build_services()
    aggregators = build_memory()

    pipeline = Pipeline([
        transport.input(),        # 1. microphone audio arrives, 20 ms at a time
        stt,                      # 2. ears: audio -> text
        aggregators.user(),       # 3. add your words to the conversation
        llm,                      # 4. brain: decide the reply
        tts,                      # 5. mouth: text -> audio
        transport.output(),       # 6. audio goes back to the browser
        aggregators.assistant(),  # 7. remember what the agent said
    ])
    worker = PipelineWorker(pipeline, params=PipelineParams(enable_metrics=True))

    @transport.event_handler("on_client_connected")
    async def on_connected(transport, client):
        await worker.queue_frames([TTSSpeakFrame(GREETING)])     # speak first

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(transport, client):
        await worker.cancel()

    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    runner.add_workers(worker)
    await runner.run()


if __name__ == "__main__":
    if "--check" in sys.argv:
        stt, llm, tts = build_services()
        aggregators = build_memory()
        Pipeline([stt, aggregators.user(), llm, tts, aggregators.assistant()])
        print("Pipeline built: ears -> memory -> brain -> mouth -> memory. Ready to run.")
        sys.exit(0)
    if config.use_mock():
        print("This chapter needs a real SARVAM_API_KEY in .env (see Chapter 2.3).")
        sys.exit(1)
    from pipecat.runner.run import main
    main()
