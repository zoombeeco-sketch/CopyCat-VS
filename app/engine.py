"""In-process, local speech generation. No external synthesis service."""
from functools import lru_cache
from io import BytesIO
import os

import numpy as np
import soundfile as sf

from models import OMNI


@lru_cache(maxsize=1)
def load_engine():
    import torch
    from omnivoice import OmniVoice

    gpu = torch.cuda.is_available()
    if not gpu:
        torch.set_num_threads(max(1, min(8, (os.cpu_count() or 2) - 1)))
    print('Loading OmniVoice on', 'NVIDIA GPU' if gpu else 'CPU', flush=True)
    model = OmniVoice.from_pretrained(
        str(OMNI), device_map='cuda:0' if gpu else 'cpu',
        dtype=torch.float16 if gpu else torch.float32, local_files_only=True,
    )
    return model.eval()


def synthesize(text, speed, reference, transcript, language):
    model = load_engine()
    audio = model.generate(text=text, speed=speed, language=language,
                           ref_audio=reference, ref_text=transcript,
                           num_step=32 if model.device.type == 'cuda' else 16)[0]
    if not audio.size or not np.isfinite(audio).all() or np.max(np.abs(audio)) < 1e-5:
        raise ValueError('The model produced no usable speech. Review the selected passages.')
    out = BytesIO()
    sf.write(out, audio, model.sampling_rate, format='WAV', subtype='PCM_16')
    return out.getvalue()
