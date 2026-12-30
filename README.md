<p align="center">
  <img src="assets/copycat-vs.png" width="144" height="144" alt="CopyCat VS: a cat wearing headphones with a sound wave across its face">
</p>

# CopyCat VS

Turn a recording of your voice into English speech on a Windows PC. CopyCat VS builds a reusable voice profile from long recordings, lets you adjust the reading speed, and saves the result as a WAV file. Recording analysis and speech generation run locally.

**[Download CopyCat VS for Windows x64](https://github.com/zoombeeco-sketch/CopyCat-VS/releases/latest/download/CopyCat-VS-Windows-x64.zip)** · [Release notes](https://github.com/zoombeeco-sketch/CopyCat-VS/releases/latest) · [Model terms](NOTICE.txt)

> **Noncommercial use only.** Use your own voice or get the speaker's permission. Tell listeners when you share synthetic speech.

## Install on Windows

You need a 64-bit Windows PC and an internet connection for the first launch. You don't need to install Python, Git, or a separate speech application. The ZIP contains the launcher, **not the models**. Setup downloads about 3.4 GB of speech models, plus Python and its dependencies. Allow additional disk space for the installed files and your recordings.

1. Download **`CopyCat-VS-Windows-x64.zip`** using the link above. On the Releases page, choose this file under **Assets**, not **Source code**.
2. Right-click the ZIP, choose **Extract All**, and open the extracted folder.
3. Double-click **`CopyCat VS.exe`**. The launcher is unsigned. Download it only from this repository's releases.
4. Review the model terms by typing `L` and pressing **Enter**. Then choose a setup option and press **Enter**:

   | Option | Choose this if… |
   | --- | --- |
   | `1` — CPU | You're unsure which GPU you have, or don't have an NVIDIA GPU. 16 GB of RAM is recommended. |
   | `2` — NVIDIA GPU | You have a compatible NVIDIA GPU with recent drivers. 8 GB of video memory is recommended. |

5. Keep the console window open while setup finishes. Your browser will open [CopyCat VS on this PC](http://127.0.0.1:3927/). The address is local to your computer, not a hosted website.

**Next time:** double-click `CopyCat VS.exe` again. Once setup is complete, you can work offline. Keep the console open while using the app. Press **Ctrl+C** in it when you're finished.

## Create your first voice profile

1. Under **Voice library**, enter a **Voice name**. If a profile is already open, click **New voice** first.
2. Drop a recording onto **Drop a recording or browse**, or click to select a file. WAV, MP3, M4A, and FLAC are supported.
3. Click **Build voice profile**. The app scans the recording for usable speech and transcribes the passages. Longer files take more time. You don't need to trim the recording to 75 seconds.
4. Open **Review & correct passages** to listen to individual clips. Correct any misheard words to match the audio exactly. For clips with noise, music, or a different speaker, uncheck **Use this clip**. Click **Save edits** before switching clips.
5. To expand the same profile, choose **Add recording**, select another file of the same speaker, and click **Add to this voice**.

### What should I record?

**For best cloning results, record yourself reading the script aloud.** In **Voice library**, select **Open recording script**, or use [recording-script.txt](recording-script.txt) from the Windows ZIP. The story takes about three minutes and includes all 39 sound categories in the CMU Pronouncing Dictionary. You can copy or download the text without changing the script you want to generate.

Record with your phone or computer in a quiet room, then upload the saved audio. Tell the story as if you're talking to a friend. Keep your usual accent, maintain a steady microphone distance, and pause briefly between paragraphs. Use your own voice for the dialogue rather than imitating different characters.

No specific words are required. A clear, natural recording matters more than a perfect sound count. For names or technical terms you use often, record a few extra sentences containing them and choose **Add recording**.

### What the sound count means

The profile estimates how many of 39 American English sound categories appear in the enabled transcripts. A score of **39/39** doesn't guarantee an exact voice match or perfect pronunciation. You can generate new words without recording every word in advance.

CopyCat VS uses the full recording to find examples. For each script, it selects up to three matching passages totaling up to 15 seconds and passes them to OmniVoice. It doesn't train a new model. You can see which clips were chosen under **Matched references**.

## Generate and save speech

1. Select a profile in **Voice library**. Type or paste text into **English script**, or click **Try an example**.
2. Adjust **Reading speed**. Start at **0.85×** for a relaxed pace, try **0.75×** for slower narration, or click **Normal · 1.00×** to reset. The slider ranges from 0.50× to 1.50×.
3. Click **Generate speech**. The first generation may take longer while the model loads. Listen to the result in the audio player.
4. To change the pace, move the slider and **generate again**. Reading speed changes the speech in the saved file, not the playback speed of an existing take.
5. Click **Save WAV** to download a copy. Each generated take is also saved automatically in the local `exports` folder.

**Fix a pronunciation:** Select a word in your script, open **Pronunciation helper**, type the word, and click **Look up**. Choose the pronunciation you want, then regenerate. For example, `read` can sound like *reed* (`[R IY1 D]`) or *red* (`[R EH1 D]`). If a name isn't listed, try spelling it the way it sounds.

## Find your files

Press **Windows+R**, enter `%LOCALAPPDATA%\CopyCatVS`, and press **Enter** to open the default data folder. If you set `COPYCAT_HOME`, look there instead.

| Folder | Contents |
| --- | --- |
| `profiles` | Saved voice clips and transcripts. Keep these private. |
| `exports` | Automatically saved WAV files. |
| `models` | Downloaded speech models. |

**Delete profile** removes that profile's saved clips and transcripts, not your original recordings or exported WAV files. To share the app, send the Windows release link above, not your data folder.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| Browser didn't open | Wait for the console to say the app is ready, then visit `http://127.0.0.1:3927/` on the same PC. |
| A model download stopped | Check your connection and free disk space, then launch the app again to resume. |
| Windows reports a missing runtime DLL | Install Microsoft's [Visual C++ Redistributable for x64](https://aka.ms/vs/17/release/vc_redist.x64.exe), then reopen the app. |
| Generation runs out of GPU memory | Close other GPU-heavy applications or switch to CPU using the setup command below. |
| The voice sounds wrong | Review the matched clips, correct their transcripts, and exclude passages with other speakers or background music. |

To change between CPU and NVIDIA, stop the app with **Ctrl+C**. Open PowerShell in the folder containing the executable and run:

```powershell
& '.\CopyCat VS.exe' --setup
```

## Build from source

On Windows x64, open Windows PowerShell in the repository root and run:

```powershell
.\build.ps1
```

The build uses the .NET Framework C# compiler and writes the launcher, Windows ZIP, and source ZIP to `dist`. The launcher installs its private runtime and downloads the models on first use.

## Credits and licenses

CopyCat VS uses [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) for speech generation, [Whisper English](https://huggingface.co/Systran/faster-whisper-base.en) for transcription, and the CMU Pronouncing Dictionary for pronunciation lookup. OmniVoice's pretrained weights are licensed for **noncommercial use**. See [NOTICE.txt](NOTICE.txt) and the [included license texts](licenses/) for attribution and terms.
