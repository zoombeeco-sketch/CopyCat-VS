<p align="center">
  <img src="assets/copycat-vs.png" width="144" height="144" alt="CopyCat VS: a cat wearing headphones with a sound wave across its face">
</p>

# CopyCat VS

Turn a recording of your voice into English or Hindi speech on a Windows PC. CopyCat VS builds a reusable voice profile from long recordings, lets you adjust the reading speed, and saves the result as a WAV file. Recording analysis and speech generation run locally.

**[Download CopyCat VS for Windows x64](https://github.com/zoombeeco-sketch/CopyCat-VS/releases/latest/download/CopyCat-VS-Windows-x64.zip)** · [Release notes](https://github.com/zoombeeco-sketch/CopyCat-VS/releases/latest) · [Model terms](NOTICE.txt)

> **Noncommercial use only.** Use your own voice or get the speaker's permission. Tell listeners when you share synthetic speech.

## Install on Windows

You need a 64-bit Windows PC and an internet connection for the first launch. You don't need to install Python, Git, or a separate speech application. The ZIP contains the launcher, **not the models**. Setup downloads about 3.9 GB of speech models, plus Python and its dependencies. Allow additional disk space for the installed files and your recordings.

**Updating from 1.1 or earlier?** Close the old launcher, extract the new Windows ZIP and run the new executable with the same data folder. The first launch downloads about 486 MB for Hindi transcription. Existing profiles open as English; no reimport is needed.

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

1. Under **Voice library**, choose the **Recording language** spoken in your audio and enter a **Voice name**. If a profile is already open, click **New voice** first. Keep recordings in one language per profile.
2. Drop a recording onto **Drop a recording or browse**, or click to select a file. WAV, MP3, M4A, and FLAC are supported.
3. Click **Build voice profile**. The app scans the recording for usable speech and transcribes the passages. Longer files take more time. You don't need to trim the recording to 75 seconds.
4. Open **Review & correct passages** to listen to individual clips. Correct any misheard words to match the audio exactly. For clips with noise, music, or a different speaker, uncheck **Use this clip**. Click **Save edits** before switching clips.
5. To expand the same profile, choose **Add recording**, select another file of the same speaker, and click **Add to this voice**.

### What should I record?

**For best cloning results, record yourself reading the script aloud.** Choose your recording language in **Voice library** and open its script. Both stories take about three minutes. You can copy or download either without changing the speech script.

- [English recording script](recording-script.txt)
- [हिन्दी में रिकॉर्डिंग के लिए कहानी](recording-script-hi.txt)

Record with your phone or computer in a quiet room, then upload the saved audio. Tell the story as if you're talking to a friend. Keep your usual accent, maintain a steady microphone distance, and pause briefly between paragraphs. Use your own voice for the dialogue rather than imitating different characters.

No specific words are required. A clear, natural recording matters more than a perfect sound count. For names or technical terms you use often, record a few extra sentences containing them and choose **Add recording**.

### What the sound count means

English profiles use the 39 CMU American English sound categories. Hindi profiles estimate common consonants, vowels and nasalization from Devanagari spelling. Hindi spelling does not always predict pronunciation: an inherent vowel may be silent, and a transcript may omit a nukta. The count is a recording guide, not an acoustic test or a guarantee of voice similarity.

CopyCat VS uses the full recording to find examples. For each script, it selects up to three matching passages totaling up to 15 seconds and passes them to OmniVoice. It doesn't train a new model. You can see which clips were chosen under **Matched references**.

## Speak Hindi with an English or Hindi profile

1. Select your existing English profile, or use **New voice → Recording language → Hindi** to import a Hindi recording.
2. Set **Speech language** to **Hindi · हिन्दी**. Type or paste Devanagari, for example: **नमस्ते! आज सुबह मौसम बहुत अच्छा है।**
3. Adjust the reading speed and choose **Generate speech**. You can also select English with a Hindi profile.

Switching the speech language does not translate the text or change the profile. Write Hindi in Devanagari, not Romanized Hindi. Cross-language speech may change the accent or pronunciation. For the most consistent results, use clear recordings in the language you want to hear.

## Generate and save speech

1. Select a profile in **Voice library** and choose **Speech language**. Type or paste your text into **Speech script**, or click **Try an example**.
2. Adjust **Reading speed**. Start at **0.85×** for a relaxed pace, try **0.75×** for slower narration, or click **Normal · 1.00×** to reset. The slider ranges from 0.50× to 1.50×.
3. Click **Generate speech**. The first generation may take longer while the model loads. Listen to the result in the audio player.
4. To change the pace, move the slider and **generate again**. Reading speed changes the speech in the saved file, not the playback speed of an existing take.
5. Click **Save WAV** to download a copy. Each generated take is also saved automatically in the local `exports` folder.

**Fix an English pronunciation:** Select a word in your script, open **Pronunciation helper**, type the word, and click **Look up**. Choose the pronunciation you want, then regenerate. For example, `read` can sound like *reed* (`[R IY1 D]`) or *red* (`[R EH1 D]`). If a name isn't listed, try spelling it the way it sounds.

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

CopyCat VS uses [OmniVoice](https://huggingface.co/k2-fsa/OmniVoice) for speech generation, [Whisper English](https://huggingface.co/Systran/faster-whisper-base.en) and [multilingual Whisper](https://huggingface.co/Systran/faster-whisper-small) for transcription, and the CMU Pronouncing Dictionary for English pronunciation lookup. OmniVoice's pretrained weights are licensed for **noncommercial use**. See [NOTICE.txt](NOTICE.txt) and the [included license texts](licenses/) for attribution and terms.
