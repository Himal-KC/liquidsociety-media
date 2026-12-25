"""Generate voice lines on GitHub Actions with free engines. usage: tts_run.py tts/jobs/<name>.json"""
import json, sys, os, asyncio, subprocess
job = json.load(open(sys.argv[1])); name = os.path.splitext(os.path.basename(sys.argv[1]))[0]
out = f"tts/out/{name}"; os.makedirs(out, exist_ok=True)
lines = job['lines']
for eng in job['engines']:
    kind, voice = eng['engine'], eng.get('voice', '')
    tag = eng['tag']; d = f"{out}/{tag}"; os.makedirs(d, exist_ok=True)
    try:
        if kind == 'edge':
            import edge_tts
            async def go():
                for i, t in enumerate(lines):
                    for attempt in range(6):
                        try:
                            c = edge_tts.Communicate(t, voice, rate=eng.get('rate', '+0%'), pitch=eng.get('pitch', '+0Hz'))
                            await c.save(f"{d}/{i}.mp3"); break
                        except Exception as e:
                            print('retry', i, attempt, repr(e)[:80]); await asyncio.sleep(4 + attempt * 4)
                    else:
                        raise RuntimeError(f'line {i} failed')
            asyncio.run(go())
            for i in range(len(lines)):
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f"{d}/{i}.mp3", '-ar', '24000', '-ac', '1', f"{d}/{i}.wav"], check=True); os.remove(f"{d}/{i}.mp3")
        elif kind == 'chatterbox':
            import torch, torchaudio as ta
            from chatterbox.tts import ChatterboxTTS
            m = ChatterboxTTS.from_pretrained(device='cpu')
            for i, t in enumerate(lines):
                w = m.generate(t, exaggeration=eng.get('exaggeration', .5), cfg_weight=eng.get('cfg', .5), audio_prompt_path=eng.get('ref'))
                ta.save(f"{d}/{i}.wav", w, m.sr)
        print('ok', tag)
    except Exception as e:
        print('FAIL', tag, repr(e)[:300])
