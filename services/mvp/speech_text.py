"""Cut a reply into short pieces, so a slow local voice can start before the whole reply is synthesized."""
import re

SENTENCE = re.compile(r'[^。！？!?；;…\n]+(?:[。！？!?；;…\n]+[”’」』）)"\']*|$)')
SHORTEST = 8
LONGEST = 48


def pieces(text):
    result = []
    for sentence in (match.group().strip() for match in SENTENCE.finditer(text)):
        while len(sentence) > LONGEST:
            cut = max((sentence.rfind(mark, SHORTEST, LONGEST) for mark in '，,、：: '), default=-1)
            cut = cut + 1 if cut > 0 else LONGEST
            result.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if not sentence:
            continue
        if result and (len(sentence) < SHORTEST or len(result[-1]) < SHORTEST) and len(result[-1]) + len(sentence) <= LONGEST:
            result[-1] += sentence
        else:
            result.append(sentence)
    return [piece for piece in result if re.search(r'\w', piece)]
