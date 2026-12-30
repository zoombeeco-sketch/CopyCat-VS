"""CopyCat VS local speech workspace."""
from contextlib import contextmanager
from datetime import datetime
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile
import threading
from typing import Literal
from uuid import uuid4, UUID
import webbrowser

import torch
import av
from fastapi import FastAPI, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import uvicorn

from engine import synthesize
from models import HOME
from voice import RATE, GAP, INVENTORIES, dictionary, features, passages, prepare, reference, select, transcribe, wav_bytes

Language = Literal['en', 'hi']
ROOT = Path(__file__).resolve().parent
LIBRARY = HOME / 'profiles'
TAKES = HOME / 'exports'
for folder in (LIBRARY, TAKES):
    folder.mkdir(parents=True, exist_ok=True)
tempfile.tempdir = str(LIBRARY)
PORT = 3927
HOST = f'127.0.0.1:{PORT}'
URL = 'http://' + HOST
DEVICE = 'NVIDIA GPU' if torch.cuda.is_available() else 'CPU'
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
lock = threading.Lock()
progress = ''
cancel = threading.Event()


@app.middleware('http')
async def local_only(request: Request, call_next):
    if (request.headers.get('host') != HOST or request.headers.get('origin', URL) != URL
            or request.headers.get('sec-fetch-site') == 'cross-site'
            or (request.method != 'GET' and request.headers.get('x-copycat') != '1')):
        return Response(status_code=403)
    result = await call_next(request)
    result.headers['Cache-Control'] = 'no-store'
    result.headers['X-Content-Type-Options'] = 'nosniff'
    result.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'none'"
    return result


@app.get('/')
def home():
    return FileResponse(ROOT / 'index.html')


@app.get('/favicon.ico')
def icon():
    return FileResponse(ROOT.parent / 'assets' / 'copycat-vs.ico', media_type='image/x-icon')


@app.get('/recording-script.txt')
def recording_script():
    return FileResponse(ROOT.parent / 'recording-script.txt', media_type='text/plain; charset=utf-8')


@app.get('/recording-script-hi.txt')
def hindi_recording_script():
    return FileResponse(ROOT.parent / 'recording-script-hi.txt', media_type='text/plain; charset=utf-8')


@app.get('/app.js')
def javascript():
    return FileResponse(ROOT / 'app.js', media_type='text/javascript')


@contextmanager
def operation(label):
    global progress
    if not lock.acquire(blocking=False):
        raise HTTPException(409, 'Another job is running.')
    try:
        cancel.clear()
        progress = label
        yield
    except torch.OutOfMemoryError:
        raise HTTPException(503, 'Out of memory. Close other GPU apps or choose CPU in setup.')
    except av.error.FFmpegError:
        raise HTTPException(422, 'Could not decode this recording. Try exporting it as WAV.')
    except ValueError as error:
        raise HTTPException(422, str(error))
    except OSError as error:
        raise HTTPException(500, f'Could not access the local files: {error}')
    finally:
        progress = ''
        lock.release()


@app.get('/status')
def status():
    return {'app': 'CopyCat VS', 'device': DEVICE, 'progress': progress}


@app.post('/cancel')
def stop_import():
    cancel.set()
    return {'stopping': True}


def load(uid):
    path = LIBRARY / uid.hex / 'profile.json'
    if not path.exists():
        raise HTTPException(404, 'This profile no longer exists.')
    profile = json.loads(path.read_text(encoding='utf-8'))
    profile.setdefault('language', 'en')  # Profiles created before 1.2.
    profile['sound_count'] = len(INVENTORIES[profile['language']])
    return profile


def save(folder, profile):
    language = profile['language']
    known = set()
    for clip in profile['clips']:
        if clip['enabled']:
            known.update(features(clip['text'], language)[1])
    profile['missing'] = sorted(INVENTORIES[language] - known)
    profile['sound_count'] = len(INVENTORIES[language])
    tmp = folder / 'profile.tmp'
    tmp.write_text(json.dumps(profile, ensure_ascii=False), encoding='utf-8')
    tmp.replace(folder / 'profile.json')


@app.get('/profiles')
def profiles():
    entries = []
    for path in LIBRARY.glob('*/profile.json'):
        profile = load(UUID(path.parent.name))
        entries.append({'id': profile['id'], 'name': profile['name'], 'language': profile['language']})
    return sorted(entries, key=lambda item: item['name'].lower())


@app.get('/profiles/{uid}')
def profile_detail(uid: UUID):
    return load(uid)


@app.delete('/profiles/{uid}')
def forget(uid: UUID):
    with operation('Deleting profile'):
        load(uid)
        shutil.rmtree(LIBRARY / uid.hex)
    return {'removed': True}


@app.post('/import')
def ingest(audio: UploadFile, name: str = Form('', max_length=100), append: UUID | None = Form(None),
           language: Language = Form('en')):
    global progress
    with operation('Reading recording'):
        uid = append or uuid4()
        profile = load(uid) if append else {'id': uid.hex, 'name': name.strip(), 'language': language,
                                            'duration': 0, 'clips': []}
        if profile['language'] != language:
            raise ValueError('Use a new voice profile for recordings in another language.')
        if not profile['name']:
            raise ValueError('Enter a name for this voice.')
        folder = LIBRARY / uid.hex
        before = len(profile['clips'])
        duration = 0
        # Only publish a profile after every passage has been processed. An
        # interrupted append must never replace or delete existing recordings.
        with tempfile.TemporaryDirectory(dir=LIBRARY) as temp:
            for offset, samples in passages(audio.file):
                if cancel.is_set():
                    raise HTTPException(409, 'Import stopped. Your library is unchanged.')
                duration = offset + len(samples)
                seconds = duration // RATE
                progress = f'Scanned {seconds // 60}:{seconds % 60:02} · {len(profile["clips"]) - before} passages saved'
                prepared = prepare(samples)
                if prepared is None:
                    continue
                trim, pcm, quality = prepared
                wav = wav_bytes(pcm)
                text = transcribe(wav, language)
                if not features(text, language)[0]:
                    continue
                filename = uuid4().hex + '.wav'
                (Path(temp) / filename).write_bytes(wav)
                profile['clips'].append({'file': filename, 'text': text, 'quality': quality,
                    'samples': len(pcm), 'start': profile['duration'] + (offset + trim) / RATE,
                    'enabled': True})
            if cancel.is_set():
                raise HTTPException(409, 'Import stopped. Your library is unchanged.')
            if len(profile['clips']) == before:
                raise ValueError('No clear speech detected. Check the recording language and use one speaker.')
            profile['duration'] += duration / RATE
            folder.mkdir(exist_ok=True)
            for file in Path(temp).glob('*.wav'):
                file.replace(folder / file.name)
            save(folder, profile)
        return profile


class Correction(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    enabled: bool


def get_clip(profile, index):
    if not 0 <= index < len(profile['clips']):
        raise HTTPException(404, 'Passage not found.')
    return profile['clips'][index]


@app.put('/profiles/{uid}/{index}')
def correct(uid: UUID, index: int, edit: Correction):
    with operation('Saving changes'):
        profile = load(uid)
        if not edit.text.strip():
            raise ValueError('Keep the transcript aligned with this passage.')
        get_clip(profile, index).update(text=edit.text.strip(), enabled=edit.enabled)
        save(LIBRARY / uid.hex, profile)
        return profile


@app.get('/profiles/{uid}/{index}')
def listen(uid: UUID, index: int):
    clip = get_clip(load(uid), index)
    return FileResponse(LIBRARY / uid.hex / clip['file'], media_type='audio/wav')


@app.get('/pronounce')
def pronounce(word: str):
    return dictionary().get(word.strip().lower().replace('’', "'"), [])


class Script(BaseModel):
    uid: UUID
    text: str
    language: Language = 'en'


def match_script(script):
    if not script.text.strip():
        raise HTTPException(422, 'Enter a speech script.')
    if script.language == 'hi' and not re.search('[अ-ह]', script.text):
        raise HTTPException(422, 'Enter Hindi in Devanagari, for example: नमस्ते।')
    profile = load(script.uid)
    chosen = select(profile['clips'], script.text, profile['language'], script.language)
    if not chosen:
        raise HTTPException(422, 'Enable at least one passage.')
    return chosen


@app.post('/match')
def match(script: Script):
    chosen = match_script(script)
    return {'clips': chosen, 'seconds': (sum(c['samples'] for c in chosen) + GAP * (len(chosen) - 1)) / RATE}


class RenderScript(Script):
    speed: float = Field(default=1.0, ge=0.5, le=1.5)


@app.post('/render')
def render(script: RenderScript):
    with operation('Generating speech locally on ' + DEVICE + '…'):
        chosen = match_script(script)
        audio = reference(LIBRARY / script.uid.hex, chosen)
        wav = synthesize(script.text.strip(), script.speed, audio, ' '.join(c['text'] for c in chosen),
                         script.language)
        target = TAKES / datetime.now().strftime('CopyCat-%Y%m%d-%H%M%S-%f.wav')
        target.write_bytes(wav)
        return Response(wav, media_type='audio/wav')


if __name__ == '__main__':
    print('CopyCat VS is ready at', URL, flush=True)
    if '--serve' not in sys.argv:
        threading.Timer(1, webbrowser.open, args=(URL,)).start()
    uvicorn.run(app, host='127.0.0.1', port=PORT, access_log=False, proxy_headers=False)
