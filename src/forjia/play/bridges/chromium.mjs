// Opens the browser for `forjia engine run|capture` and `forjia play run`: FORJIA_CHROMIUM, else the
// project's own Playwright build, else `other`, the Chromium another version of Playwright
// downloaded (found by forjia.env.browser).
export function isMissing(error) {
  return /Executable doesn't exist|install/i.test(String(error));
}

export async function launchChromium(playwright, options, other) {
  const named = process.env.FORJIA_CHROMIUM;
  try {
    return await playwright.chromium.launch({ ...options, executablePath: named || undefined });
  } catch (error) {
    if (named || !other || !isMissing(error)) throw error;
    console.log(`Playwright's own Chromium is missing; using ${other}`);
    return playwright.chromium.launch({ ...options, executablePath: other });
  }
}
