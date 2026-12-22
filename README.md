# Build Your First AI Calling Agent: course code

Code for the book *Build Your First AI Calling Agent* by Abhishek Gupta,
SARGVISION Intelligence. Hotel Kanchan, Green Nest PG and Northstar Tech are
fictional. All prices in `data/` are example values.

## Get the code (no account needed)

1. Click the green **Code** button above, then **Download ZIP**.
2. Save it in Documents and unzip it.
3. Rename the folder from `ai-call-agent-course-main` to `ai-call-agent-course`, so it matches the book.

## Start here

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (Mac)
pip install -r requirements.txt
copy .env.example .env          (Windows)
cp .env.example .env            (Mac)
python 00_setup/hello.py
python doctor.py               (checks your setup and prints any fixes)
```

With `SARVAM_API_KEY=mock` in `.env`, everything except Chapter 9's browser
room runs in **practice mode**: no internet, no cost, fixed sample answers.
An adult puts a real Sarvam AI key in `.env` for live mode.

## How you build

From Chapter 3 on, an AI coding partner does most of the typing: GitHub
Copilot in VS Code (agent mode; free Student plan for verified students
13+) or, for adults 18+, Google Antigravity. Copy a card from `prompts/`,
review what it builds in `my_agent/`, then run the chapter's check, e.g.
`python checks/check_ch10.py`. Never let the partner open `.env`.

## Folders

| Folder | Book chapter | Runs without a microphone? |
|---|---|---|
| 00_setup | 2 Set up your computer | yes |
| 01_python_basics | 3 Your AI coding partner (reading practice) | yes |
| 02_sound | 4 Sound is numbers | yes (sample file) |
| 03_speech_to_text | 5 Ears | yes (sample files) |
| 04_llm_chat | 6 Brain | yes |
| 05_text_to_speech | 7 Mouth | yes (saves a WAV) |
| 06_voice_loop | 8 First voice loop | yes with `--file` |
| 07_realtime_agent | 9 Real-time conversation | `--check` only; talking needs a mic and a key |
| 08_tools_booking | 10 Tools that book rooms | yes (`--demo`) |
| 09_memory | 11 Memory | yes (`--demo`) |
| 10_safety | 12 Safety | yes (`--demo`) |
| 11_speed | 13 Make it fast | yes (real numbers need a key) |
| 12_phone_optional | 14 Phone line | needs an adult's business account |
| 13_capstone_events | 15 Capstone | yes (`--demo`) |
| shared | used by Chapters 5 to 15 | |
| tests | `python tests/run_all.py` checks everything | |
| prompts | Every prompt card in the book, to paste into your AI coding partner | |
| my_agent | Your own work, built with your AI coding partner | |
| checks | Done-when checks for `my_agent` (`--reference` runs them on the answer key) | yes |
| design | Mermaid diagrams (open at mermaid.live, or view on GitHub) | |
| solutions | Answer keys for the Chapter 3 and 12 builds | |
| doctor.py | The setup doctor: `python doctor.py` | yes |
| checks/catch_up.py | Fell behind? `python checks/catch_up.py 10` copies a working answer into `my_agent` and keeps yours as `.mine` | yes |

Every agent from Chapter 10 on runs three ways: in the terminal, with
`--demo` (the book's sample call), or with `--voice` (browser room at
http://localhost:7860).

## The final stack

| Part | Company or tool | Why |
|---|---|---|
| Ears, brain, mouth | Sarvam AI (saaras, sarvam-105b, Bulbul) | Indian languages; allows under-18 use with a parent's consent and guidance |
| Agent server | Pipecat 1.19.0 | Open source; browser test room with no account |
| Phone line (Chapter 14, optional) | Plivo | Built into Pipecat; Indian numbers after business KYC |
| Public address for phone tests | Cloudflare quick tunnel | Free, no account; testing only |

## Stuck?

1. Read the last line of the error.
2. Run `python doctor.py`.
3. See the chapter's "What went wrong?" box and Appendix B in the book.
4. Ask your AI coding partner with the "Fix an error" card (`prompts/ch03.md`, card 3). Never paste `.env`.
5. Ask a classmate, teacher or mentor.
6. Ask in [Discussions](https://github.com/sargvision-ai/ai-call-agent-course/discussions). Never post a key or anyone's personal details.

