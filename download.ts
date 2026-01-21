// deno run --allow-net --allow-read --allow-write download.ts

const INDEX_FILE = "./index";
const OUT_DIR = "./out";

const BASE_URL =
  "https://medibang.com/drive-api/v1/materials/brushes/";

const HEADERS = {
  "Content-Type": "application/json",
  "User-Agent": "MediBangPaintAndroid/22.3 SDKVersion 35",
  "x-medibang-app-key": "Fj36smELpN-TGgSO8vTE6Aso6iG4t5V9",
};

const BODY = '{"body":{"multiBrushSupported":"true"}}';

// --- ensure output dir ---
await Deno.mkdir(OUT_DIR, { recursive: true });

// --- load index ---
const indexRaw = await Deno.readTextFile(INDEX_FILE);
const index = JSON.parse(indexRaw);

const items = index?.body?.items ?? [];
console.log(`Found ${items.length} items`);

for (const item of items) {
  const id = item.id;
  if (!id) continue;

  const outFile = `${OUT_DIR}/${id}.json`;

  // skip existing
  try {
    await Deno.stat(outFile);
    console.log(`SKIP ${id}`);
    continue;
  } catch {
    // file does not exist → continue
  }

  const url = `${BASE_URL}${id}/`;
  console.log(`GET ${id}`);

  try {
    const res = await fetch(url, {
      method: "POST",
      headers: HEADERS,
      body: BODY,
    });

    if (!res.ok) {
      console.error(`FAIL ${id}: ${res.status}`);
      continue;
    }

    const raw = await res.text(); // ⚠️ raw, no pretty-print
    await Deno.writeTextFile(outFile, raw);

  } catch (err) {
    console.error(`ERROR ${id}:`, err);
  }
}
