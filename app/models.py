"""CopyCat VS private storage and verified, resumable model downloads."""
import hashlib
import os
from pathlib import Path
from urllib.request import Request, urlopen

HOME = Path(os.getenv('COPYCAT_HOME') or Path(os.environ['LOCALAPPDATA']) / 'CopyCatVS')
MODELS = HOME / 'models'
WHISPER = {'en': MODELS / 'whisper-base.en', 'hi': MODELS / 'whisper-small'}
OMNI = MODELS / 'omnivoice'

SOURCES = [
    (WHISPER['hi'], 'Systran/faster-whisper-small', '536b0662742c02347bc0e980a01041f333bce120', {
        'config.json': (2370, 'b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828'),
        'tokenizer.json': (2203239, 'fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab'),
        'vocabulary.txt': (459861, '34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913'),
        'model.bin': (483546902, '3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671'),
    }),
    (WHISPER['en'], 'Systran/faster-whisper-base.en', '3d3d5dee26484f91867d81cb899cfcf72b96be6c', {
        'config.json': (2227, 'f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb'),
        'tokenizer.json': (2128466, '929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df'),
        'vocabulary.txt': (422309, 'ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf'),
        'model.bin': (145216508, '2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef'),
    }),
    (OMNI, 'k2-fsa/OmniVoice', '3fc979d1cd72492cd679c5ac2611e0d7ac047ba1', {
        'config.json': (2238, '5e359117e13b420c5e0c925d4aba650d624767131f1d1746928f8b850d5dc372'),
        'tokenizer_config.json': (533, '49f78845596a82bf15c83673794bdf9f76f812b11f60ab6a2239d9be65b00676'),
        'chat_template.jinja': (4168, 'a55ee1b1660128b7098723e0abcd92caa0788061051c62d51cbe87d9cf1974d8'),
        'audio_tokenizer/config.json': (2531, 'eefb20806f7104e77c9a5277c9df0f9bb8826b08eb1d4e8ab2b9829b6ef9fac1'),
        'audio_tokenizer/preprocessor_config.json': (206, 'ae61eea88558608ee2fa86d2aec9fce8d99a5ff75d09cb7651ccce21ae1d9084'),
        'tokenizer.json': (11423986, '408f669b7e2b045fdf54201d815bd364e6667dbd845115da81239c40bc6dcfd1'),
        'audio_tokenizer/model.safetensors': (805665628, 'fe7c5e8785e0a05833e1bfc3e002ec7f55af21e306b2e7154a448c1f54ccfb0d'),
        'model.safetensors': (2450344112, '730839316de585f4c8298ec0e1712efc10fb19c6fa4e36eb741cb8d51ebcf6aa'),
    }),
]


def download(url, target, size, checksum):
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + '.part')
    offset = part.stat().st_size if part.exists() else 0
    if offset < size:
        req = Request(url, headers={'Range': f'bytes={offset}-'} if offset else {})
        with urlopen(req, timeout=120) as response:
            if response.status == 200:
                offset = 0
            elif response.status != 206 or not response.headers['Content-Range'].startswith(f'bytes {offset}-'):
                raise OSError(f'Invalid download range for {target.name}')
            with part.open('ab' if offset else 'wb') as out:
                shown = -1
                while data := response.read(1024 * 1024):
                    out.write(data)
                    percent = out.tell() * 100 // size
                    if percent != shown:
                        print(f'\r  {target.name}  {percent}% of {size / 1e6:.1f} MB', end='', flush=True)
                        shown = percent
                print()
    if part.stat().st_size < size:
        raise OSError('Download interrupted. Launch again to resume.')
    with part.open('rb') as stream:
        valid = hashlib.file_digest(stream, 'sha256').hexdigest() == checksum
    if not valid:
        part.unlink()
        raise OSError(f'Integrity check failed for {target.name}. Relaunch to download it again.')
    part.replace(target)


def install():
    for folder, repo, revision, files in SOURCES:
        for name, (size, checksum) in files.items():
            target = folder / name
            if not target.exists() or target.stat().st_size != size:
                print(f'Downloading {repo} / {name}')
                download(f'https://huggingface.co/{repo}/resolve/{revision}/{name}', target, size, checksum)


if __name__ == '__main__':
    install()
