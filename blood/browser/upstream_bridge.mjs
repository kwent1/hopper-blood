// Compatibility shim for the unchanged Hopper check-worker. Append to the
// self-contained hopper_browser.mjs when creating the explicit browser build.
// It exposes only strict public MIT Fabric source-starter subsets; no translated gameplay or verified port claims.
let browserBlood;
export default async function init({module_or_path} = {}) {
  if (browserBlood) return;
  if (!module_or_path) throw new Error("Blood browser requires an explicit WASM URL");
  const url = new URL(module_or_path,globalThis.location.href);
  if (url.origin !== globalThis.location.origin) throw new Error("Blood browser WASM must be same-origin");
  const response = await fetch(url,{credentials:"same-origin"});
  if (!response.ok) throw new Error("Blood browser WASM unavailable");
  browserBlood = await BrowserBlood.fromBytes(await response.arrayBuffer());
}
export function slug(text) { return browserBlood.slug(text) ?? undefined; }
export function project_url(text) { return browserBlood.project_url(text); }
export class Checker {
  constructor(library) {
    this.impl = browserBlood.checker(library);
    this.privateChoices = new Map();
  }
  entries() { return this.impl.entries(); }
  start(project,slug,game,priv) {
    const r = this.impl.start(project,slug,game,priv);
    if (!r.report) {
      if (this.privateChoices.size>=64) this.privateChoices.clear();
      this.privateChoices.set(slug,!!priv);
    }
    return JSON.stringify(r.report ? {report:r.report.checked} : r);
  }
  pick(project,slug,versions,game) {
    const priv=this.privateChoices.get(slug)||false;
    this.privateChoices.delete(slug);
    return JSON.stringify(this.impl.pick(project,slug,versions,game,priv));
  }
  check(project,slug,versions,game,jar,priv) {
    // Preserve original JSON for the unchanged existing worker; the standalone
    // BrowserBlood API returns the complete provenance envelope for developers.
    return JSON.stringify(this.impl.check(project,slug,versions,game,jar,priv).checked);
  }
  port(project,slug,versions,game,jar,target,build,priv) {
    return this.impl.port(project,slug,versions,game,jar,target,build,priv);
  }
}
