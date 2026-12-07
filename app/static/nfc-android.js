/* Web-NFC-Ersatz für die Android-App: stellt NDEFReader bereit und leitet an die native Android-NFC-API weiter
   (Objekt "WZNative", von der App eingebunden). In normalen Browsern ohne WZNative passiert nichts. */
(function () {
  if (!window.WZNative) return;
  const N = window.WZNative;
  const readers = new Set();
  let nextId = 1;
  const pending = {};
  const b64 = s => { const bin = atob(s), u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };
  const sync = () => (readers.size ? N.startScan() : N.stopScan());
  const abortErr = () => new DOMException('abgebrochen', 'AbortError');

  window.__wzNfc = {
    reading(ev) {
      const records = ev.records.map(r => ({ recordType: r.recordType, mediaType: r.mediaType, lang: r.lang, encoding: r.encoding,
        data: r.data == null ? undefined : new DataView(b64(r.data).buffer) }));
      const e = { serialNumber: ev.serialNumber, message: { records }, nativeInfo: ev.info };
      [...readers].forEach(rd => rd.onreading && rd.onreading(e));
    },
    readingError() { [...readers].forEach(rd => rd.onreadingerror && rd.onreadingerror(new Event('readingerror'))); },
    result(id, ok, name, msg) {
      const p = pending[id]; if (!p) return; delete pending[id];
      ok ? p.res() : p.rej(new DOMException(msg || 'NFC-Fehler', name || 'NetworkError'));
    },
  };

  class NDEFReader {
    constructor() { this.onreading = null; this.onreadingerror = null; }
    scan(opts) {
      const signal = opts && opts.signal;
      if (signal && signal.aborted) return Promise.reject(abortErr());
      if (!N.nfcEnabled()) return Promise.reject(new DOMException('NFC ist am Handy ausgeschaltet oder nicht vorhanden.', 'NotSupportedError'));
      readers.add(this); sync();
      if (signal) signal.addEventListener('abort', () => { readers.delete(this); sync(); });
      return Promise.resolve();
    }
    write(message, opts) {
      const signal = opts && opts.signal;
      if (signal && signal.aborted) return Promise.reject(abortErr());
      if (!N.nfcEnabled()) return Promise.reject(new DOMException('NFC ist am Handy ausgeschaltet oder nicht vorhanden.', 'NotSupportedError'));
      const id = nextId++;
      const recs = (message.records || []).map(r => ({ recordType: r.recordType, data: typeof r.data === 'string' ? r.data : null, mediaType: r.mediaType || null, lang: r.lang || null }));
      return new Promise((res, rej) => {
        pending[id] = { res, rej };
        if (signal) signal.addEventListener('abort', () => { if (pending[id]) { delete pending[id]; N.cancelWrite(id); rej(abortErr()); } });
        N.write(id, JSON.stringify(recs));
      });
    }
    makeReadOnly() {
      const id = nextId++;
      return new Promise((res, rej) => { pending[id] = { res, rej }; N.makeReadOnly(id); });
    }
  }
  window.NDEFReader = NDEFReader;
})();
