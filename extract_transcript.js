// ORDER OF OPERATIONS
// 1. Navigate to desired vocab page: (i.e. https://prepswift.gregmat.com/content/group-4a-vocab-in-detail)
// 2. Open transcript tab
// 3. Paste into DEVTOOLS CONSOLE (F12), may have to type allow pasting
// 4. Save transcript.json (overwrite is fine) to the folder with code in it
// 5. run 'python build_flashcards.py transcript.json flashcards.json' in VSCODE console
// 6. run 'start study.html' in VSCODE console

// PASTE INTO CONSOLE with the Transcript tab open. (F12)
(async function extractTranscript() {
  const list = document.getElementById("transcript-list");
  if (!list) return console.error("transcript-list not found — open the Transcript tab first.");

  // Find the real scrollable ancestor (previous guess often matched nothing)
  let scroller = list;
  while (scroller && scroller.scrollHeight <= scroller.clientHeight + 5) {
    scroller = scroller.parentElement;
  }
  if (!scroller) scroller = document.scrollingElement;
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
  collect();
  let lastTop = -1;
  while (scroller.scrollTop !== lastTop) {
    lastTop = scroller.scrollTop;
    scroller.scrollTop += scroller.clientHeight * 0.8;
    await sleep(200);
    collect();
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