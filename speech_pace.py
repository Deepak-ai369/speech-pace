#!/usr/bin/env python3
"""speech_pace - what a practice session sounds like, measured from its transcript.

An interview practice product tells someone they were nervous. That is a feeling, not
feedback. The same session, measured, says they took 4.1 seconds to start answering,
spoke at 168 words a minute, filled 9 percent of their words with "um" and "like", and
their longest silence sat right after the hardest question. That is something a person
can practise against.

This reads a timestamped transcript and reports those numbers per answer, then for the
session.

Usage:
    python3 speech_pace.py session.json
    python3 speech_pace.py --selftest
"""
import argparse
import json
import re
import sys

FILLERS = ("um", "uh", "like", "you know", "sort of", "kind of", "basically",
           "actually", "i mean", "so yeah")
COMFORTABLE_WPM = (110, 175)
GOOD_START_SECONDS = 2.5


def words(text):
    """Words with punctuation stripped, so "know," and "know" match the same filler."""
    cleaned = re.sub(r"[^\w'\s-]", " ", text or "")
    return [word for word in cleaned.replace("-", " ").split() if word.strip()]


def filler_count(text):
    """How many filler words, counting the multi-word ones once each."""
    lowered = " ".join(words(text)).lower()
    total = 0
    for filler in FILLERS:
        total += len(re.findall(r"(?<!\w)" + re.escape(filler) + r"(?!\w)", lowered))
    return total


def analyse_answer(answer):
    """The numbers for one question and its answer."""
    said = words(answer.get("transcript"))
    seconds = float(answer.get("duration_seconds") or 0)
    start = answer.get("start_delay_seconds")

    wpm = round(len(said) / (seconds / 60.0), 1) if seconds > 0 else None
    fillers = filler_count(answer.get("transcript"))
    filler_rate = round(fillers / len(said) * 100, 1) if said else None

    findings = []
    if not said:
        findings.append("no answer recorded")
    if start is not None and start > GOOD_START_SECONDS:
        findings.append("took %.1fs to start, over the %.1fs mark" % (start, GOOD_START_SECONDS))
    if wpm is not None and wpm > COMFORTABLE_WPM[1]:
        findings.append("fast at %.0f words a minute" % wpm)
    if wpm is not None and wpm < COMFORTABLE_WPM[0]:
        findings.append("slow at %.0f words a minute" % wpm)
    if filler_rate is not None and filler_rate > 5:
        findings.append("%.0f percent of the words were fillers" % filler_rate)
    if len(said) < 25 and said:
        findings.append("answer is short at %d words" % len(said))

    return {"question": answer.get("question") or "?",
            "words": len(said), "wpm": wpm, "filler_rate": filler_rate,
            "start_delay": start, "findings": findings}


def analyse_session(session):
    answers = [analyse_answer(item) for item in session.get("answers") or []]
    spoken = [answer for answer in answers if answer["words"]]
    total_words = sum(answer["words"] for answer in spoken)
    total_seconds = sum(float(item.get("duration_seconds") or 0)
                        for item in session.get("answers") or [])
    overall_wpm = round(total_words / (total_seconds / 60.0), 1) if total_seconds > 0 else None
    delays = [answer["start_delay"] for answer in spoken if answer["start_delay"] is not None]

    return {"answers": answers,
            "overall_wpm": overall_wpm,
            "median_start_delay": sorted(delays)[len(delays) // 2] if delays else None,
            "answers_with_findings": sum(1 for answer in answers if answer["findings"])}


def report(session):
    result = analyse_session(session)
    lines = ["%d answer(s), %d with something to work on."
             % (len(result["answers"]), result["answers_with_findings"])]
    if result["overall_wpm"] is not None:
        lines.append("session pace: %.0f words a minute" % result["overall_wpm"])
    if result["median_start_delay"] is not None:
        lines.append("median time to start answering: %.1fs" % result["median_start_delay"])
    for answer in result["answers"]:
        pace = "%.0f wpm" % answer["wpm"] if answer["wpm"] is not None else "no pace"
        fill = "%.0f%% fillers" % answer["filler_rate"] if answer["filler_rate"] is not None else ""
        lines.append("")
        lines.append("  %s" % answer["question"][:70])
        lines.append("    %d words, %s %s" % (answer["words"], pace, fill))
        for finding in answer["findings"]:
            lines.append("    - %s" % finding)
    return "\n".join(lines)


SESSION = {"answers": [
    {"question": "Tell me about yourself.",
     "transcript": "I am a computer science graduate and I build Java services, mostly Spring "
                   "Boot APIs with React in front, and I like the part where a thing goes live.",
     "duration_seconds": 12, "start_delay_seconds": 1.2},
    {"question": "Why should we hire you?",
     "transcript": "Um, I think, like, basically I am, you know, sort of good at, um, building "
                   "things and, like, I mean, I learn fast, um, and I, like, ship.",
     "duration_seconds": 20, "start_delay_seconds": 5.4},
    {"question": "Describe a hard bug.",
     "transcript": "Yes.",
     "duration_seconds": 3, "start_delay_seconds": 0.8},
]}


def selftest():
    result = analyse_session(SESSION)
    first, second, third = result["answers"]

    assert first["findings"] == [], first["findings"]
    assert first["wpm"] == 145.0, first["wpm"]

    assert any("took 5.4s to start" in finding for finding in second["findings"]), second
    assert any("fillers" in finding for finding in second["findings"]), second
    assert any("slow at" in finding for finding in second["findings"]), second

    assert third["words"] == 1, third["words"]
    assert any("answer is short" in finding for finding in third["findings"]), third

    assert result["answers_with_findings"] == 2, result["answers_with_findings"]
    assert result["median_start_delay"] == 1.2, result["median_start_delay"]

    # A multi-word filler counts once, not once per word.
    assert filler_count("you know, you know, it is fine") == 2, filler_count("you know, you know, it is fine")
    # A filler inside a longer word is not a filler.
    assert filler_count("I dislike umbrella policies") == 0, filler_count("I dislike umbrella policies")

    text = report(SESSION)
    assert text.startswith("3 answer(s), 2 with something to work on."), text
    assert "median time to start answering: 1.2s" in text, text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Measure a practice session from its transcript.")
    parser.add_argument("path")
    args = parser.parse_args(argv[1:])
    with open(args.path, encoding="utf-8") as handle:
        print(report(json.load(handle)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
