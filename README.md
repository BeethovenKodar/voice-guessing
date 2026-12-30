# Voice guessing game

A simple social game where listeners are presented with short sound clips of voices/(sounds) from famous persons that the listeners should guess.

1. Place links to YouTube videos/shorts in `input.csv` and provide other column names, that is: \<correct-answer>,\<yt-link>,\<start-time-seconds>,\<duration-seconds>.
2. `python3 -m venv .venv`
3. `source .venv/bin/activate`
4. `pip install -r requirements.txt`
5. `python3 main.py` (download clips, cut clips and generate resulting sound file)
6. Resulting sound file is located at `output/new-years-voice-guessing.mp3` and correct answer at `output/new-years-voice-guessing-answers.txt`
