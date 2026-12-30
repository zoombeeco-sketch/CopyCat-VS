'use strict';
const $ = id => document.getElementById(id);
let profile = null, online = false, busy = false, looking = 0, timer, resultUrl;
const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
const source = $('sourceLanguage'), target = $('targetLanguage');
const languageName = {en: 'English', hi: 'Hindi'};
const script = () => ({uid: profile?.id, text: $('script').value.trim(), language: target.value});

async function api(path, method = 'GET', body) {
  const headers = {'X-CopyCat': '1'};
  if (body && !(body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(body);
  }
  const response = await fetch(path, {method, headers, body});
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(typeof error.detail === 'string' ? error.detail : `Request failed (${response.status}). Check the CopyCat VS window.`);
  }
  return path === '/render' ? response.blob() : response.json();
}
function notice(message, error = false) {
  $('message').hidden = !message;
  $('message').classList.toggle('error', error);
  $('notice').textContent = message;
  if (error) $('message').scrollIntoView({block:'nearest'});
}
function buttons() {
  $('generate').disabled = busy || !online || !profile?.clips.some(c => c.enabled) || !script().text || !$('script').validity.valid;
  $('build').disabled = busy;
}
async function status() {
  try {
    const state = await api('/status');
    online = true;
    $('status').textContent = `Local · ${state.device}`;
    if (busy && state.progress) {
      notice(state.progress);
      $('cancel').hidden = !state.progress.startsWith('Scanned');
    }
  } catch {
    online = false;
    $('status').textContent = 'Restart CopyCat VS';
  }
  $('status').classList.toggle('ready', online);
  buttons();
  setTimeout(status, busy ? 1100 : 4000);
}
async function run(message, fn) {
  if (busy) return;
  busy = true;
  document.querySelector('.grid').inert = true;
  notice(message);
  try { await fn(); notice(''); }
  catch (error) { notice(error.message, true); }
  finally {
    busy = false;
    document.querySelector('.grid').inert = false;
    $('cancel').hidden = true;
    buttons();
  }
}
function updateMatch() {
  const version = ++looking;
  clearTimeout(timer);
  const data = script();
  const hindi = data.language === 'hi';
  const wrongScript = data.text && (hindi ? !/[अ-ह]/.test(data.text) : /[अ-ह]/.test(data.text) && !/[a-z]/i.test(data.text));
  const hint = hindi ? 'Enter Hindi in Devanagari, e.g. नमस्ते।' : 'Enter the words you want spoken in English.';
  $('script').setCustomValidity(wrongScript ? hint : '');
  $('languageHint').textContent = hint + (source.value !== target.value ? ' Cross-language speech can change the accent. Text is not translated.' : '');
  $('words').textContent = `${data.text ? data.text.split(/\s+/).length : 0} words`;
  $('match').hidden = true;
  buttons();
  if (!profile || !data.text || wrongScript || !profile.clips.some(c => c.enabled)) return;
  timer = setTimeout(async () => {
    try {
      const info = await api('/match', 'POST', data);
      if (version !== looking) return;
      const title = document.createElement('strong');
      title.textContent = `Matched references · ${info.seconds.toFixed(1)} s`;
      $('match').replaceChildren(title);
      for (const c of info.clips) {
        const row = document.createElement('p');
        row.textContent = `${clock(c.start)}  ·  ${c.text}`;
        $('match').append(row);
      }
      $('match').hidden = false;
    } catch (e) { if (version === looking) notice(e.message, true); }
  }, 350);
}
function playClip() {
  const index = $('clips').selectedIndex;
  const c = profile.clips[index];
  $('player').src = `/profiles/${profile.id}/${index}`;
  $('transcript').value = c.text;
  $('enabled').checked = c.enabled;
}
function show(p, index = 0) {
  if (profile?.id !== p?.id && resultUrl) {
    $('output').pause();
    URL.revokeObjectURL(resultUrl);
    resultUrl = null;
    $('result').hidden = true;
  }
  if (p) source.value = p.language;
  source.disabled = !!p;
  if (!$('script').value.trim() && p?.id !== profile?.id) target.value = source.value;
  profile = p;
  $('profiles').value = p?.id || '';
  $('profile').hidden = !p;
  $('importer').reset();
  $('importer').hidden = !!p;
  $('nameField').hidden = !!p;
  $('name').required = !p;
  $('fileName').textContent = 'Drop a recording or browse';
  $('build').textContent = p ? 'Add to this voice' : 'Build voice profile';
  $('add').textContent = 'Add recording';
  $('player').removeAttribute('src');
  $('player').load();
  if (p) {
    $('duration').textContent = clock(p.duration);
    $('count').textContent = `${p.clips.filter(c => c.enabled).length}/${p.clips.length}`;
    $('transcript').lang = p.language;
    const found = p.sound_count - p.missing.length;
    $('coverage').textContent = `${found}/${p.sound_count}`;
    $('bar').style.width = `${100 * found / p.sound_count}%`;
    $('missing').textContent = p.missing.length ? `Not yet found: ${p.missing.join(' · ')}` : `All ${p.sound_count} categories found in transcripts.`;
    $('coverageHelp').textContent = (p.language === 'hi'
      ? 'Hindi coverage estimates common sounds from Devanagari spelling, including vowel signs and nasal marks.'
      : 'English coverage estimates American English phonemes using CMU pronunciations.') + ' It does not measure voice similarity.';
    $('clips').replaceChildren(...p.clips.map((c,i) => new Option(`${i+1} · ${clock(c.start)} · ${c.enabled ? '' : 'Off · '}${c.text.slice(0,46)}`, i)));
    $('clips').selectedIndex = index;
    playClip();
  }
  updateLanguage();
}
function updateLanguage() {
  const hindi = target.value === 'hi';
  $('script').lang = target.value;
  $('script').placeholder = hindi ? 'यहाँ हिन्दी में लिखें या पेस्ट करें…' : 'Type or paste what you want the voice to say…';
  $('pronunciation').hidden = hindi;
  $('readScript').textContent = `Open ${languageName[source.value]} recording script →`;
  updateMatch();
}
source.onchange = () => {
  if (!$('script').value.trim()) target.value = source.value;
  updateLanguage();
};
target.onchange = updateLanguage;
async function library(selected) {
  const list = await api('/profiles');
  $('library').hidden = !list.length;
  $('profiles').replaceChildren(...list.map(p => new Option(`${p.name} · ${languageName[p.language]}`, p.id)));
  show(selected || (list.length ? await api('/profiles/' + list[0].id) : null));
}
$('new').onclick = () => { show(null); $('name').focus(); };
$('profiles').onchange = () => run('Opening profile…', async () => show(await api('/profiles/' + $('profiles').value)));
$('add').onclick = () => {
  $('importer').hidden = !$('importer').hidden;
  $('add').textContent = $('importer').hidden ? 'Add recording' : 'Close import';
};
$('delete').onclick = () => {
  if (confirm(`Delete the saved clips and transcripts for ${profile.name}? Original recordings and exported files are not affected.`)) {
    run('Deleting profile…', async () => { await api('/profiles/' + profile.id, 'DELETE'); await library(); });
  }
};
$('audio').onchange = () => { $('fileName').textContent = $('audio').files[0]?.name || 'Drop a recording or browse'; };
$('importer').onsubmit = event => {
  event.preventDefault();
  run('Opening recording…', async () => {
    const data = new FormData();
    data.set('audio', $('audio').files[0]);
    data.set('language', source.value);
    if (profile) data.set('append', profile.id);
    else data.set('name', $('name').value);
    $('message').scrollIntoView({block:'nearest'});
    await library(await api('/import', 'POST', data));
  });
};
$('cancel').onclick = async () => {
  try { await api('/cancel', 'POST'); $('cancel').hidden = true; }
  catch (error) { notice(error.message, true); }
};
$('clips').onchange = playClip;
$('save').onclick = () => run('Saving passage…', async () => {
  const i = $('clips').selectedIndex;
  show(await api(`/profiles/${profile.id}/${i}`, 'PUT', {text:$('transcript').value, enabled:$('enabled').checked}), i);
});
const passage = $('passage');
$('readScript').onclick = async () => {
  const language = source.value;
  if (passage.lang !== language) {
    const file = language === 'hi' ? '/recording-script-hi.txt' : '/recording-script.txt';
    try {
      const response = await fetch(file);
      if (!response.ok) throw new Error('Recording script unavailable.');
      const story = await response.text();
      if (source.value !== language) return;
      passage.textContent = story.trim();
      passage.lang = language;
      $('reader').querySelector('a').href = file;
      $('readerTitle').textContent = `Record yourself reading ${languageName[language]} aloud`;
    } catch {
      notice('Could not open the recording script. Check that CopyCat VS is running.', true);
      return;
    }
  }
  $('copyStory').textContent = 'Copy script';
  $('reader').showModal();
  passage.scrollTop = 0;
  passage.focus();
};
$('copyStory').onclick = async () => {
  try {
    await navigator.clipboard.writeText(passage.textContent);
    $('copyStory').textContent = 'Copied';
  } catch {
    window.getSelection().selectAllChildren(passage);
    $('copyStory').textContent = 'Press Ctrl+C';
  }
};
$('example').onclick = () => {
  $('script').value = target.value === 'hi'
    ? 'नमस्ते! आज सुबह मौसम बहुत अच्छा है। क्या आप मेरे साथ सैर पर चलेंगे?'
    : 'Good morning. Before we begin, take a moment to imagine the sound of rain on a quiet street.';
  updateMatch();
};
$('script').oninput = updateMatch;
const speed = $('speed');
const rateLabel = rate => `${rate.toFixed(2)}×`;
function showSpeed() {
  $('pace').value = rateLabel(speed.valueAsNumber);
  speed.setAttribute('aria-valuetext', `${speed.valueAsNumber} times normal reading speed`);
}
speed.value = localStorage.getItem('readingSpeed') ?? speed.defaultValue;
showSpeed();
speed.oninput = showSpeed;
speed.onchange = () => localStorage.setItem('readingSpeed', speed.value);
$('normalSpeed').onclick = () => {
  speed.value = '1';
  showSpeed();
  localStorage.setItem('readingSpeed', speed.value);
};
$('lookup').onsubmit = async event => {
  event.preventDefault();
  try {
    const choices = await api('/pronounce?word=' + encodeURIComponent($('word').value));
    $('options').replaceChildren();
    if (!choices.length) $('options').textContent = 'No dictionary match. Try a phonetic spelling in the script.';
    for (const sounds of choices) {
      const b = document.createElement('button');
      b.className = 'secondary';
      b.textContent = `[${sounds}]`;
      b.onclick = () => {
        const field = $('script');
        field.setRangeText(b.textContent, field.selectionStart, field.selectionEnd, 'end');
        field.focus(); updateMatch();
      };
      $('options').append(b);
    }
  } catch (e) { notice(e.message, true); }
};
$('generate').onclick = () => run('Generating speech locally…', async () => {
  $('message').scrollIntoView({block:'nearest'});
  const rate = speed.valueAsNumber;
  const wav = await api('/render', 'POST', {...script(), speed: rate});
  $('takeSpeed').textContent = `${languageName[target.value]} · ${rateLabel(rate)}`;
  if (resultUrl) URL.revokeObjectURL(resultUrl);
  resultUrl = URL.createObjectURL(wav);
  $('output').src = $('download').href = resultUrl;
  $('result').hidden = false;
  $('result').scrollIntoView({block:'nearest'});
});
status();
run('Opening library…', () => library());
