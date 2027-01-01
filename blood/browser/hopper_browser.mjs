// Experimental isolated Blood WebAssembly adapter. It does not automatically fetch
// or install anything; the caller supplies the module bytes and public metadata.
const enc = new TextEncoder();
const dec = new TextDecoder("utf-8", { fatal: true });
const MAX_INPUT = 16 << 20;
const MAX_OUTPUT = 16 << 20;
const MAX_JAR = 200 << 20;

export class BrowserBlood {
  static async fromBytes(bytes) {
    const {instance} = await WebAssembly.instantiate(bytes, {});
    const e = instance.exports;
    if (!(e.memory instanceof WebAssembly.Memory) ||
        typeof e.blood_alloc !== "function" || typeof e.blood_free !== "function" ||
        typeof e.hopper_browser_request !== "function" || typeof e.hopper_browser_check !== "function") {
      throw new Error("Unsupported Blood browser ABI");
    }
    if (typeof e.__wasm_call_ctors === "function") e.__wasm_call_ctors();
    return new BrowserBlood(e);
  }
  constructor(exports) { this.e = exports; this.usable = true; }
  call(request, jar) {
    if (!this.usable) throw new Error("A trapped WebAssembly instance must be discarded");
    const input = enc.encode(JSON.stringify(request));
    if (input.length > MAX_INPUT) throw new Error("Browser request exceeds limit");
    if (jar !== undefined && !(jar instanceof Uint8Array)) throw new Error("Expected Uint8Array JAR");
    if (jar && jar.length > MAX_JAR) throw new Error("Browser JAR exceeds limit");
    const e = this.e;
    const allocations = [];
    const allocate = (bytes, size) => {
      const n = Math.max(1, size);
      const p = e.blood_alloc(n, 16) >>> 0;
      if (!p) throw new Error("Blood WASM allocation failed");
      allocations.push([p,n]);
      // Creating views after allocation is mandatory: allocation may grow linear memory.
      if (bytes) new Uint8Array(e.memory.buffer,p,size).set(bytes);
      return p;
    };
    let raw;
    let trapped = false;
    try {
      const p = allocate(input,input.length);
      const j = jar === undefined ? 0 : allocate(jar,jar.length);
      let size = 1 << 20;
      let out = allocate(null,size);
      const invoke = () => jar === undefined
        ? e.hopper_browser_request(p,input.length,out,size)
        : e.hopper_browser_check(p,input.length,j,jar.length,out,size);
      let n = invoke();
      if (n < 0) {
        size = -n;
        if (size > MAX_OUTPUT) throw new Error("Blood WASM reply exceeds limit");
        out = allocate(null,size);
        n = invoke();
      }
      if (n <= 0 || n > size) throw new Error("Invalid Blood WASM reply length");
      raw = dec.decode(new Uint8Array(e.memory.buffer,out,n));
    } catch (err) {
      // Never re-enter a trapped runtime, including through its free routine.
      if (err instanceof WebAssembly.RuntimeError) { this.usable=false; trapped=true; }
      throw err;
    } finally {
      if (!trapped) {
        try { for (const [ptr,n] of allocations.reverse()) e.blood_free(ptr,n); }
        catch (err) { this.usable=false; throw err; }
      }
    }
    const reply = JSON.parse(raw);
    if (!reply.ok) throw new Error(reply.error || "Blood browser request failed");
    return reply.value;
  }
  slug(text) { return this.call({op:"slug",text}); }
  project_url(text) { return this.call({op:"project_url",text}); }
  checker(library) { return new BloodChecker(this,library); }
}
export class BloodChecker {
  constructor(blood,library) {
    this.blood=blood;
    this.library=typeof library==="string"?JSON.parse(library):library;
    this.count=blood.call({op:"library_entries",library:this.library});
  }
  entries() { return this.count; }
  start(project,slug,game,priv=false) {
    const p=typeof project==="string"?JSON.parse(project):project;
    return this.blood.call({op:"start",project:p,slug,game,private:priv});
  }
  pick(project,slug,versions,game,priv=false) {
    const p=typeof project==="string"?JSON.parse(project):project;
    const v=typeof versions==="string"?JSON.parse(versions):versions;
    return this.blood.call({op:"pick_file",project:p,slug,versions:v,game,private:priv});
  }
  check(project,slug,versions,game,jar,priv=false) {
    const p=typeof project==="string"?JSON.parse(project):project;
    const v=typeof versions==="string"?JSON.parse(versions):versions;
    return this.blood.call({op:"check",project:p,slug,versions:v,game,private:priv,library:this.library},jar);
  }
  portOriginal(project,slug,versions,game,jar,target,build="",priv=false) {
    return this.port(project,slug,versions,game,jar,target,build,priv,true);
  }
  port(project,slug,versions,game,jar,target,build="",priv=false,original=false) {
    if (!project || !versions || !(jar instanceof Uint8Array)) throw new Error("Native browser starter needs original project/version metadata and JAR bytes; other workloads require original Hopper.");
    const p=typeof project==="string"?JSON.parse(project):project;
    const v=typeof versions==="string"?JSON.parse(versions):versions;
    const result=this.blood.call({op:original?"port_original":"port",project:p,slug,versions:v,game,target,build,private:priv,library:this.library},jar);
    const bytes=Uint8Array.from(atob(result.bytes_b64),c=>c.charCodeAt(0));
    return {name:result.name,bytes,scope:result.scope,port_verified:result.port_verified,free(){}};
  }
}
