"""Stream one speaker's recording into reusable, pause-bounded references."""
from collections import defaultdict
from functools import lru_cache
from io import BytesIO
from importlib.resources import files
import re
import unicodedata
import wave

import av
import numpy as np
import soundfile as sf

from models import WHISPER

RATE = 24000
FRAME = RATE // 50                 # 20 ms energy frames
WINDOW = RATE * 7
GAP = int(RATE * 0.15)
BUDGET = RATE * 15
DATA = files('cmudict') / 'data'
PHONES = {row.split()[0] for row in (DATA / 'cmudict.phones').read_text().splitlines()}
# Hindi coverage is an orthographic estimate, not a phonetic transcription.
HINDI_VOWELS = 'अआइईउऊएऐओऔ'
MATRAS = dict(zip('ािीुूेैोौ', HINDI_VOWELS[1:]))
HINDI_CONSONANTS = set('कखगघचछजझटठडढणतथदधनपफबभमयरलवशसह') | {'ड़', 'ढ़', 'फ़', 'ज़'}
INVENTORIES = {'en': PHONES, 'hi': HINDI_CONSONANTS.union(HINDI_VOWELS, {'ँ/ं'})}


@lru_cache(maxsize=1)
def dictionary():
    pronunciations = defaultdict(list)
    with (DATA / 'cmudict.dict').open(encoding='utf-8') as source:
        for row in source:
            word, sounds = row.partition('#')[0].strip().split(maxsplit=1)
            pronunciations[word.partition('(')[0]].append(sounds)
    return dict(pronunciations)


@lru_cache(maxsize=1)
def recognizer(language):
    from faster_whisper import WhisperModel
    return WhisperModel(str(WHISPER[language]),
                        device='cpu', compute_type='int8', cpu_threads=4, local_files_only=True)


def transcribe(wav, language):
    segments, _ = recognizer(language).transcribe(
        BytesIO(wav), language=language, beam_size=1, temperature=0,
        condition_on_previous_text=False, without_timestamps=True)
    return ' '.join(segment.text.strip() for segment in segments).strip()


def hindi_features(text):
    # NFC makes precomposed and combining nukta spellings equivalent.
    words = set(re.findall(r'[अ-ह][\u0900-\u0957ॢॣ]*', unicodedata.normalize('NFC', text)))
    sounds, pairs = set(), set()
    for word in words:
        units = re.findall(r'[क-ह]़?|.', word)
        phones = []
        for i, unit in enumerate(units):
            if unit in ('ं', 'ँ'):
                phones.append('ँ/ं')
            elif unit in MATRAS or unit in HINDI_VOWELS:
                phones.append(MATRAS.get(unit, unit))
            elif 'क' <= unit[0] <= 'ह':
                consonant = unit if unit in HINDI_CONSONANTS else unit[0]
                phones.append('श' if consonant == 'ष' else consonant)
                # Estimate the inherent vowel only before another consonant.
                if i + 1 < len(units) and 'क' <= units[i + 1][0] <= 'ह':
                    phones.append('अ')
        sounds.update(INVENTORIES['hi'].intersection(phones))
        pairs.update(zip(phones, phones[1:]))
    return words, sounds, pairs


def features(text, language='en'):
    """Estimate sounds from spellings, respecting explicit OmniVoice CMU tags."""
    if language == 'hi':
        return hindi_features(text)
    lexicon = dictionary()
    words, sounds, pairs = set(), set(), set()
    for item in re.findall(r'\[[A-Z0-9 ]+\]|[a-z]+(?:\'[a-z]+)*', text.replace('’', "'"), re.I):
        if item.startswith('['):
            pronunciation = item[1:-1].upper()
        else:
            word = item.lower()
            words.add(word)
            if word not in lexicon:
                continue
            pronunciation = lexicon[word][0]
        phones = [s.rstrip('012') for s in pronunciation.split()]
        sounds.update(PHONES.intersection(phones))
        pairs.update(zip(phones, phones[1:]))
    return words, sounds, pairs


def select(clips, script, source, target):
    # Across languages, prioritize clean, varied references over word overlap.
    words, phones, pairs = features(script, target) if source == target else (set(), set(), set())
    candidates = [(clip, features(clip['text'], source)) for clip in clips if clip['enabled']]
    used_words, used_phones, used_pairs = set(), set(), set()
    chosen = []
    remaining = BUDGET
    for _ in range(3):
        best = None
        best_score = 0
        for clip, feat in candidates:
            if clip['samples'] > remaining or clip in chosen:
                continue
            w, p, b = feat
            new = w - used_words
            if chosen and not new and not (p - used_phones):
                continue
            score = (3 * len(new & words) + len((p - used_phones) & phones)
                     + 1.5 * len((b - used_pairs) & pairs) + .25 * len(p - used_phones)
                     + 5 * clip['quality'])
            if score > best_score:
                best_score, best = score, (clip, feat)
        if best is None:
            break
        clip, (w, p, b) = best
        chosen.append(clip)
        remaining -= clip['samples'] + GAP
        used_words.update(w)
        used_phones.update(p)
        used_pairs.update(b)
    return sorted(chosen, key=lambda clip: clip['start'])


def energy(audio):
    frames = audio[:len(audio) // FRAME * FRAME].reshape(-1, FRAME).astype(np.float32)
    return np.sqrt(np.mean(frames * frames, axis=1))


def cut_at_pause(audio):
    levels = energy(audio)
    # Favor a quiet 100 ms boundary near five seconds. Don't let a long silence
    # consume the beginning of the next sentence in the same passage.
    quiet = np.convolve(levels, np.ones(5) / 5, 'same')
    target = np.arange(180, 340)
    cost = quiet[target] + np.max(levels) * .025 * np.abs(target - 245) / 65
    return int(target[np.argmin(cost)]) * FRAME


def passages(source):
    """Yield (absolute sample offset, PCM) without decoding the whole file into RAM."""
    # Small uploads are still in a w+b spool; PyAV must not infer output mode.
    with av.open(source, mode='r', options={'protocol_whitelist': 'pipe'}) as container:
        if not container.streams.audio:
            raise ValueError('No audio track found. Choose a recording with speech.')
        convert = av.AudioResampler(format='s16', layout='mono', rate=RATE)
        buffer = np.empty(WINDOW, dtype=np.int16)
        offset = filled = 0
        def frames():
            for frame in container.decode(audio=0):
                yield from convert.resample(frame)
            yield from convert.resample(None)
        for frame in frames():
            samples = frame.to_ndarray().reshape(-1)
            while len(samples):
                n = min(len(samples), WINDOW - filled)
                buffer[filled:filled + n] = samples[:n]
                samples = samples[n:]
                filled += n
                if filled == WINDOW:
                    cut = cut_at_pause(buffer)
                    yield offset, buffer[:cut]
                    filled -= cut
                    buffer[:filled] = buffer[cut:]
                    offset += cut
        if filled:
            yield offset, buffer[:filled]


def prepare(audio):
    if len(audio) < RATE:
        return None
    levels = energy(audio)
    peak = float(levels.max())
    active = np.flatnonzero(levels > max(18, peak * .045))
    if len(active) < 35:
        return None
    start = max(0, int(active[0]) - 5) * FRAME
    end = min(len(audio), (int(active[-1]) + 6) * FRAME)
    part = audio[start:end].astype(np.float32)
    rms = float(np.sqrt(np.mean(part * part)))
    clipped = np.mean(np.abs(part) >= 32760)
    if clipped > .03:
        return None
    density = len(active) * FRAME / len(part)
    contrast = 1 - float(np.percentile(levels, 15)) / peak
    quality = (density + contrast) * .5 * (1 - min(1, clipped * 30))
    # Match loudness across takes without introducing new clipping. Short fades
    # suppress clicks when the speaker left no pause between words.
    part *= min(3200 / rms, 30500 / float(np.max(np.abs(part))))
    fade = np.linspace(0, 1, RATE // 200, dtype=np.float32)
    part[:len(fade)] *= fade
    part[-len(fade):] *= fade[::-1]
    return start, part.astype('<i2'), round(float(quality), 4)


def wav_bytes(pcm):
    buf = BytesIO()
    with wave.open(buf, 'wb') as out:
        out.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
        out.writeframes(pcm)
    return buf.getvalue()


def reference(folder, chosen):
    length = sum(c['samples'] for c in chosen) + GAP * (len(chosen) - 1)
    audio = np.zeros(length, dtype=np.float32)
    offset = 0
    for clip in chosen:
        end = offset + clip['samples']
        sf.read(folder / clip['file'], out=audio[offset:end])
        offset = end + GAP
    return audio, RATE
