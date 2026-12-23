# GRE Vocabulary Flashcards

Turn a vocabulary video into flashcards you can study, edit and track on your own computer. It is optimized for PrepSwift's transcript panel, but it can work with a transcript from any video.

**No coding needed.** You copy and paste a few commands. Your cards stay on your computer.

```
video transcript  →  flashcards  →  study in your browser  →  edits save to your files
    (Step 1)          (Step 2)            (Step 3)                   (Step 4)
```

| Your video | How you get the transcript | Results |
|---|---|---|
| **PrepSwift lesson** | A script saves it for you | Best, because the tool is tuned for these lessons |
| **YouTube or any other video** | You copy and paste it into a text file | Good when the speaker defines words clearly, such as "the next word is *candid*, which means honest" or "*candid* means honest". Casual conversation may give few or no cards. |

## What you need

- A video with a transcript. For PrepSwift lessons, you need an account that can open them.
- **Google Chrome** or **Microsoft Edge**
- **Python 3** (free, installed below)

## One-time setup

### 1. Install Python

Download it from [python.org/downloads](https://www.python.org/downloads/) and run the installer.

**Windows:** if the installer shows a box that says **Add python.exe to PATH**, tick it.

### 2. Download this project

1. At the top of this page, click the green **Code** button, then **Download ZIP**.
2. Unzip it. On Windows, right-click the file and choose **Extract All**.
3. Open the folder until you see `study.html` inside. This is your **project folder**.

### 3. Open a command window in the project folder

You will do this each time you make cards or study.

- **Windows:** open the project folder, click the address bar at the top, type `cmd` and press Enter.
- **Mac:** open the **Terminal** app, type `cd` and a space, drag the project folder into the window and press Enter.

Check that Python works:

| Windows | Mac |
|---|---|
| `python --version` | `python3 --version` |

You should see `Python 3` and some more numbers.

**On a Mac, type `python3` wherever this guide says `python`.**

---

## Step 1: Save the transcript

### Option A: PrepSwift lesson

Example: `https://prepswift.gregmat.com/content/group-4a-vocab-in-detail`

1. In Chrome or Edge, sign in to PrepSwift and open a vocabulary lesson.
2. Click the lesson's **Transcript** tab so you can see the text.
3. In another tab, open [`extract_transcript.js`](extract_transcript.js) here on GitHub and click the **Copy raw file** icon (two overlapping squares).
4. Go back to the lesson and press **F12** (Mac: **Cmd + Option + J**). Click **Console**.
5. Paste the code and press Enter. If the browser blocks pasting, type `allow pasting`, press Enter and paste again.
6. Wait while the transcript scrolls by itself. A file called `transcript.json` downloads when it finishes.
7. Move `transcript.json` from Downloads into your project folder. Replace the old one if asked.

> **Stay safe:** code pasted into the Console can act as you on that website. Only paste code you trust. This script reads the transcript, saves it as a file and copies it to your clipboard. It sends nothing anywhere.

### Option B: YouTube or any other video

1. Open the video's transcript. On YouTube, expand the description and click **Show transcript**. Not every video has one.
2. Select all of the transcript text and copy it. Timestamps are fine to include.
3. Paste it into Notepad (Mac: TextEdit, then choose **Format > Make Plain Text**).
4. Save it as `transcript.txt` in your project folder.

## Step 2: Turn it into flashcards

Pick the command that matches your video:

| Video | Command |
|---|---|
| PrepSwift, longer "in detail" lesson | `python build_flashcards2.py transcript.json group_5` |
| PrepSwift, short run-through | `python build_flashcards.py transcript.json group_5` |
| YouTube or any other video | `python build_flashcards.py transcript.txt my_words` |

Change `group_5` or `my_words` to the name you want for the set. Use letters, numbers and `_`, with no spaces. The name `master` is reserved.

**If you are asked about a word:** video captions sometimes mishear words. Type the correct spelling and press Enter, or just press Enter to keep the word as it is.

**If you are told a word is out of alphabetical order:** PrepSwift lessons go in alphabetical order, so this can reveal a misheard word. For other videos, just press Enter to keep it.

When it finishes, you will see something like this:

```
Wrote 30 cards to sets/group_5.json
```

You now have two files in the `sets` folder:

- `group_5.json` holds this lesson's cards
- `master.json` holds the words from every lesson you have added

**Fewer cards than you expected?** This is common, because captions are messy. For PrepSwift lessons, try these with the same set name:

- Run the other PrepSwift command from the table.
- Add `--expect 45` to the end of the "in detail" command. It usually finds more words, plus a few that aren't vocabulary, which you can delete while studying.

For any video, you can also add missing words yourself in Step 4.

> **Running a command again with the same set name replaces that set**, including any edits you made to it.

## Step 3: Study

1. In the command window, run:

   ```
   python -m http.server 8000 --bind 127.0.0.1
   ```

2. Leave that window open. In Chrome or Edge, go to **http://localhost:8000/study.html**
3. Click **Open sets folder…**, choose the `sets` folder inside your project folder and allow access.
4. Pick a set from the dropdown. Choose `master.json` to study everything.

| Key | What it does |
|---|---|
| Space | Flip the card |
| 1 | Missed it (its progress starts over) |
| 2 | Got it (two in a row retires the card) |
| B | Look at the previous card |
| E | Edit the card |
| D | Delete the card |

Each card comes back until you get it right twice in a row. The session ends when every card is retired.

When you are done, close the browser tab and the command window. To study again, repeat this step.

## Step 4: Update your cards

**Fix a definition, synonyms or notes:** press **E**, make the change and click **Save changes**. It saves to both the lesson set and `master.json`.

**Remove a card:** press **D** and confirm. It is removed from both files, and there is no undo.

**Fix the spelling of the word itself:**

1. Open the set, such as `sets/group_5.json`, in Notepad or TextEdit.
2. Change the text after `"front":` and save.
3. Run `python rebuild_master.py` to update the master list.

**Add a missing word:** in the same kind of file, copy a whole card from its `{` to its `},`, paste it below that card and change the text. Then run `python rebuild_master.py`.

**Add another lesson:** repeat Steps 1 and 2 with a new set name. New words join `master.json` automatically.

**Back up your cards:** copy the `sets` folder somewhere safe. Your right and wrong counts are kept in your browser, so they don't move with the folder.

---

## Something not working?

| Problem | Try this |
|---|---|
| `python` is not recognized or not found | On a Mac, use `python3`. On Windows, try `py` instead, or reinstall Python with **Add python.exe to PATH** ticked. |
| `can't open file` or `No such file or directory` | The command window is in the wrong folder, or the transcript file isn't in the project folder. Redo setup step 3. |
| Console says `transcript-list not found` | The script only works on PrepSwift. For other videos, use Option B. On PrepSwift, click the **Transcript** tab on the lesson, then paste the code again. |
| No file downloaded | The transcript was also copied. Paste it into a new text file and save it as `transcript.json` in the project folder. |
| "Direct saving needs a local server" | Use Chrome or Edge, and open `http://localhost:8000/study.html` instead of double-clicking `study.html`. |
| `Address already in use` | Another window is already running it. Close that one and try again. |
| I use Firefox or Safari | Click **Load a single file…** instead. After editing, press **E**, then **Download set**, to keep your changes. |
| I kept a misspelling by accident | Open `corrections.json`, fix the word on the right-hand side, save and run Step 2 again. |

## What each file does

| File | Purpose |
|---|---|
| `extract_transcript.js` | Saves a PrepSwift transcript from your browser |
| `build_flashcards.py` | Makes cards from short PrepSwift lessons and other videos |
| `build_flashcards2.py` | Makes cards from longer "in detail" PrepSwift lessons |
| `rebuild_master.py` | Rebuilds `master.json` from all of your sets |
| `study.html` | The study page |
| `corrections.json` | Caption mistakes and their correct spellings |
| `words.txt` | English word list used for spell-checking |
| `sets/` | Your flashcards, created the first time you run Step 2 |

## About the content

This is an independent project and is not affiliated with GregMat or PrepSwift. Lesson content belongs to its owners, so transcripts and card sets are not included here. Please keep the ones you make for your own study.

## License

The code is available under the [MIT License](LICENSE). It does not cover lesson content or `words.txt`, which comes from [dwyl/english-words](https://github.com/dwyl/english-words).
