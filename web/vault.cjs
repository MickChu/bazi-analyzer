(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    const webcrypto = globalThis.crypto || require("node:crypto").webcrypto;
    module.exports = factory(webcrypto);
  } else root.ZipingVault = factory(root.crypto);
})(typeof globalThis !== "undefined" ? globalThis : this, function (webcrypto) {
  "use strict";

  const FORMAT = "ziping-vault";
  const VERSION = 1;
  const ITERATIONS = 600000;
  const AAD = "ziping-vault:v1:PBKDF2-SHA256:600000:AES-GCM-256";
  const encoder = new TextEncoder();
  const decoder = new TextDecoder("utf-8", { fatal: true });

  class VaultError extends Error {
    constructor(code, message) {
      super(message);
      this.name = "VaultError";
      this.code = code;
    }
  }
  function base64Encode(bytes) {
    let binary = "";
    for (let i = 0; i < bytes.length; i += 0x8000) {
      binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    }
    if (typeof btoa === "function") return btoa(binary);
    return Buffer.from(bytes).toString("base64");
  }
  function base64Decode(text) {
    if (typeof text !== "string" || !/^[A-Za-z0-9+/]+={0,2}$/.test(text) || text.length % 4) {
      throw new VaultError("CORRUPT", "密文文件结构损坏");
    }
    try {
      if (typeof atob === "function") {
        const binary = atob(text);
        const out = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) out[i] = binary.charCodeAt(i);
        return out;
      }
      return new Uint8Array(Buffer.from(text, "base64"));
    } catch {
      throw new VaultError("CORRUPT", "密文文件结构损坏");
    }
  }
  function randomBytes(length) {
    if (!webcrypto || !webcrypto.getRandomValues) throw new VaultError("CRYPTO", "浏览器未提供安全随机数");
    return webcrypto.getRandomValues(new Uint8Array(length));
  }
  function assertCrypto() {
    if (!webcrypto?.subtle || !webcrypto.getRandomValues) {
      throw new VaultError("CRYPTO", "当前环境不支持 Web Crypto，拒绝保存命例");
    }
  }
  function validatePassword(password) {
    if (typeof password !== "string" || [...password].length < 12) {
      throw new VaultError("WEAK_PASSWORD", "口令至少 12 个字符");
    }
    const classes = [/[a-z]/, /[A-Z]/, /[0-9]/, /[^A-Za-z0-9]/].filter(re => re.test(password)).length;
    if (classes < 3 || new Set([...password]).size < 6) {
      throw new VaultError("WEAK_PASSWORD", "口令须含大写、小写、数字、符号中的至少三类，且不要重复堆积");
    }
  }
  async function deriveKey(password, salt, iterations) {
    assertCrypto();
    const material = await webcrypto.subtle.importKey("raw", encoder.encode(password), "PBKDF2", false, ["deriveKey"]);
    return webcrypto.subtle.deriveKey(
      { name: "PBKDF2", hash: "SHA-256", salt, iterations },
      material,
      { name: "AES-GCM", length: 256 },
      false,
      ["encrypt", "decrypt"]
    );
  }
  function newId() {
    if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID();
    return [...randomBytes(16)].map(v => v.toString(16).padStart(2, "0")).join("");
  }
  function sanitizeCase(item) {
    if (!item || typeof item !== "object" || !item.input || typeof item.input !== "object") {
      throw new VaultError("CORRUPT", "命例数据损坏");
    }
    const raw = item.input;
    const input = {
      calendar: raw.calendar === "lunar" ? "lunar" : "solar",
      year: Number(raw.year), month: Number(raw.month), day: Number(raw.day),
      hour: raw.hour == null ? null : Number(raw.hour), minute: raw.minute == null ? null : Number(raw.minute),
      unknownTime: Boolean(raw.unknownTime), gender: raw.gender === "女" ? "女" : "男",
      leap: Boolean(raw.leap), name: typeof raw.name === "string" ? raw.name.trim().slice(0, 40) : ""
    };
    return {
      id: typeof item.id === "string" && /^[A-Za-z0-9-]{8,64}$/.test(item.id) ? item.id : newId(),
      input, createdAt: typeof item.createdAt === "string" ? item.createdAt : new Date().toISOString(),
      updatedAt: new Date().toISOString()
    };
  }
  function validateEnvelope(envelope) {
    if (!envelope || typeof envelope !== "object" || envelope.format !== FORMAT || envelope.version !== VERSION ||
        !envelope.kdf || envelope.kdf.name !== "PBKDF2" || envelope.kdf.hash !== "SHA-256" ||
        envelope.kdf.iterations !== ITERATIONS || !envelope.cipher || envelope.cipher.name !== "AES-GCM" ||
        envelope.cipher.keyBits !== 256 || typeof envelope.kdf.salt !== "string" || typeof envelope.cipher.iv !== "string" ||
        typeof envelope.ciphertext !== "string") {
      throw new VaultError("CORRUPT", "不是受支持的子平命例库，或文件结构损坏");
    }
    const salt = base64Decode(envelope.kdf.salt), iv = base64Decode(envelope.cipher.iv);
    if (salt.length !== 32 || iv.length !== 12) throw new VaultError("CORRUPT", "密文文件参数损坏");
    return { salt, iv, ciphertext: base64Decode(envelope.ciphertext) };
  }

  class VaultSession {
    constructor(key, salt, cases) {
      this._key = key;
      this._salt = salt;
      this._cases = cases;
      this.locked = false;
    }
    static async create(password) {
      validatePassword(password);
      const salt = randomBytes(32);
      const key = await deriveKey(password, salt, ITERATIONS);
      return new VaultSession(key, salt, []);
    }
    static parse(text) {
      try {
        if (typeof text === "string") return JSON.parse(text);
        return text;
      } catch {
        throw new VaultError("CORRUPT", "命例库文件不是有效 JSON，疑似损坏");
      }
    }
    static async import(text, password) {
      assertCrypto();
      const envelope = VaultSession.parse(text);
      const { salt, iv, ciphertext } = validateEnvelope(envelope);
      try {
        const key = await deriveKey(password, salt, ITERATIONS);
        const plain = await webcrypto.subtle.decrypt(
          { name: "AES-GCM", iv, additionalData: encoder.encode(AAD), tagLength: 128 },
          key, ciphertext
        );
        const payload = JSON.parse(decoder.decode(plain));
        if (payload.format !== "ziping-vault-data" || payload.version !== VERSION || !Array.isArray(payload.cases)) {
          throw new VaultError("CORRUPT", "解密后的命例库结构损坏");
        }
        const seen = new Set();
        const cases = payload.cases.map(sanitizeCase);
        for (const item of cases) {
          if (seen.has(item.id)) throw new VaultError("CORRUPT", "命例库包含重复编号");
          seen.add(item.id);
        }
        return new VaultSession(key, salt, cases);
      } catch (error) {
        if (error instanceof VaultError) throw error;
        if (error?.name === "OperationError") throw new VaultError("AUTH", "口令错误或密文已损坏，拒绝解锁");
        throw new VaultError("CORRUPT", "密文无法解密，文件可能已损坏");
      }
    }
    _assertOpen() { if (this.locked || !this._key) throw new VaultError("LOCKED", "命例库已锁定"); }
    list() {
      this._assertOpen();
      return this._cases.map(item => ({ id: item.id, input: { ...item.input }, createdAt: item.createdAt, updatedAt: item.updatedAt }));
    }
    count() { this._assertOpen(); return this._cases.length; }
    get(id) {
      this._assertOpen();
      const found = this._cases.find(v => v.id === id);
      return found ? { ...found, input: { ...found.input } } : null;
    }
    add(input) {
      this._assertOpen();
      const item = sanitizeCase({ id: newId(), input, createdAt: new Date().toISOString() });
      this._cases.push(item);
      return { ...item, input: { ...item.input } };
    }
    replace(id, input) {
      this._assertOpen();
      const index = this._cases.findIndex(v => v.id === id);
      if (index < 0) throw new VaultError("NOT_FOUND", "命例不存在");
      this._cases[index] = sanitizeCase({ id, input, createdAt: this._cases[index].createdAt });
      return { ...this._cases[index], input: { ...this._cases[index].input } };
    }
    remove(id) {
      this._assertOpen();
      const index = this._cases.findIndex(v => v.id === id);
      if (index < 0) throw new VaultError("NOT_FOUND", "命例不存在");
      this._cases.splice(index, 1);
    }
    async encrypt() {
      this._assertOpen();
      assertCrypto();
      const iv = randomBytes(12);
      const payload = JSON.stringify({ format: "ziping-vault-data", version: VERSION, cases: this._cases });
      const ciphertext = new Uint8Array(await webcrypto.subtle.encrypt(
        { name: "AES-GCM", iv, additionalData: encoder.encode(AAD), tagLength: 128 },
        this._key, encoder.encode(payload)
      ));
      return JSON.stringify({
        format: FORMAT, version: VERSION,
        kdf: { name: "PBKDF2", hash: "SHA-256", iterations: ITERATIONS, salt: base64Encode(this._salt) },
        cipher: { name: "AES-GCM", keyBits: 256, iv: base64Encode(iv) },
        ciphertext: base64Encode(ciphertext)
      }, null, 2) + "\n";
    }
    lock() {
      if (Array.isArray(this._cases)) this._cases.length = 0;
      this._key = null;
      this._salt = null;
      this._cases = [];
      this.locked = true;
    }
  }

  return { VaultSession, VaultError, validatePassword, constants: { FORMAT, VERSION, ITERATIONS, AAD } };
});
