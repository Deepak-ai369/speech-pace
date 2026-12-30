# speech_pace

What a practice session actually sounds like, measured from its transcript.

A practice product can tell someone they seemed nervous. That is a feeling, not feedback.
The same session measured says they took 5.4 seconds to start answering the hardest
question, spoke at 145 words a minute, and filled nine percent of their words with "um"
and "like". That is something a person can practise against tomorrow.

## Run it

```bash
python3 speech_pace.py session.json
python3 speech_pace.py --selftest
```

Input shape:

```json
{"answers": [{"question": "Tell me about yourself.",
              "transcript": "I am a computer science graduate ...",
              "duration_seconds": 45, "start_delay_seconds": 1.2}]}
```

## What it measures

- speaking rate per answer, and for the whole session, against a comfortable band
- time to first word, which is where nerves show first
- filler rate, counting "you know" and "kind of" once each rather than once per word,
  and not counting "like" inside "dislike"
- answers too short to be an answer
- the median start delay across the session

Every finding names the number that failed, so the feedback is a measurement rather than
an adjective.

## Limits

It reads a transcript that already has timings. It does not judge whether the content was
any good, and it does not try to infer confidence from word choice: the numbers are the
point, and the judgement stays with the person practising.

Python 3 standard library only.

Deepak Adhikari - https://deepak-ai369.github.io
