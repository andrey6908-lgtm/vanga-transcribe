#!/usr/bin/env python3
"""Собирает mix.json (озвучка + синтезированные sfx по кадрам раскадровки),
гонит через mix.py и master_audio.py (из tools/ кита cinecode) до готового трека -14 LUFS.
Клон audio_build.py из shorts/brazil_cc."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    tools = os.path.join(HERE, 'tools')
    tl = json.load(open(os.path.join(HERE, 'in', 'timeline.json'), encoding='utf-8'))

    layers = [{
        'file': os.path.join('in', 'voice.mp3'),
        'at': 0.0,
        'gain_db': 0,
        'bus': 'dialogue',
    }]
    for cue in tl['sfx']:
        layers.append({
            'file': os.path.join('assets', 'sfx', cue['name'] + '.wav'),
            'at': cue['t'],
            'gain_db': -12,
            'bus': 'sfx',
        })

    plan = {
        'duration': tl['dur'],
        'out': os.path.join('audio', 'mix.wav'),
        'layers': layers,
    }
    os.makedirs(os.path.join(HERE, 'audio'), exist_ok=True)
    plan_path = os.path.join(HERE, 'audio', 'mix.json')
    json.dump(plan, open(plan_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    subprocess.run([sys.executable, os.path.join(tools, 'mix.py'), plan_path], cwd=HERE, check=True)
    print('mix -> audio/mix.wav')


if __name__ == '__main__':
    main()
