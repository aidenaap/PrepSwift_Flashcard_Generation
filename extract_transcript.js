// ORDER OF OPERATIONS
// 1. Navigate to desired vocab page: (i.e. https://prepswift.gregmat.com/content/group-4a-vocab-in-detail)
// 2. Open transcript tab
// 3. Paste into DEVTOOLS CONSOLE (F12), may have to type allow pasting
// 4. Save transcript.json (overwrite is fine) to the folder with code in it
// 5. run 'python build_flashcards.py transcript.json flashcards.json' in VSCODE console

// 6. When setup, run 'python -m http.server 8000' in VSCODE console to run local server
// 7. In either chrome or edge, visit http://localhost:8000/study.html to use application.

// PASTE INTO CONSOLE with the Transcript tab open. (F12)
(async function extractTranscript() {
  const list = document.getElementById("transcript-list");
  if (!list) return console.error("transcript-list not found — open the Transcript tab first.");

  // Find the real scrollable ancestor (previous guess often matched nothing)
  let scroller = list;
  while (scroller && scroller !== document.body) {
    const oy = getComputedStyle(scroller).overflowY;
    if (/(auto|scroll)/.test(oy) && scroller.scrollHeight > scroller.clientHeight + 5) break;
    scroller = scroller.parentElement;
  }
  if (!scroller || scroller === document.body) scroller = document.scrollingElement;
  console.log("Scrolling:", scroller);

  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const collected = new Map();

  const collect = () => {
    list.querySelectorAll("li[id^='transcript-cue-']").forEach((li) => {
      const idx = parseInt(li.id.replace("transcript-cue-", ""), 10);
      const textEl = li.querySelector("[class*='cueText']");
      const timeEl = li.querySelector("[class*='timestamp']");
      collected.set(idx, {
        index: idx,
        time: timeEl ? timeEl.textContent.trim() : null,
        text: textEl ? textEl.textContent.trim().replace(/^"|"$/g, "") : "",
      });
    });
  };

  // Virtualized list: items unmount when off-screen, so collect WHILE scrolling
  scroller.scrollTop = 0;
  await sleep(400);
  collect();

  let stagnant = 0;
  while (stagnant < 5) {
    const before = collected.size, top = scroller.scrollTop;
    scroller.scrollBy(0, scroller.clientHeight * 0.5);   // 50% overlap, not 80%
    await sleep(400);
    collect();

    if (collected.size > before || scroller.scrollTop !== top) {
      stagnant = 0;
    } else {
      stagnant++;
      const last = list.querySelector("li[id^='transcript-cue-']:last-child");
      if (last) last.scrollIntoView({ block: "end" });   // nudge past a capped scrollTop
      await sleep(400);
      collect();
    }
  }

  const data = [...collected.values()].sort((a, b) => a.index - b.index);
  console.log(`Extracted ${data.length} cues.`);
  if (!data.length) return console.error("No cues collected — send me the console output.");

  const json = JSON.stringify(data, null, 2);

  // Download attempt + clipboard fallback (some sites block programmatic downloads)
  try {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([json], { type: "application/json" }));
    a.download = "transcript.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    console.log("Download triggered.");
  } catch (e) {
    console.warn("Download blocked:", e);
  }
  try {
    await navigator.clipboard.writeText(json);
    console.log("Also copied JSON to clipboard — paste into a transcript.json file if no download appeared.");
  } catch {}
  window.__transcript = json; // last-resort: run copy(window.__transcript)
})();