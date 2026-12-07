package de.weihnachtszauber.app

import android.app.Activity
import android.nfc.NdefMessage
import android.nfc.NdefRecord
import android.nfc.NfcAdapter
import android.nfc.Tag
import android.nfc.tech.Ndef
import android.nfc.tech.NdefFormatable
import android.os.VibrationEffect
import android.os.Vibrator
import android.util.Base64
import android.webkit.JavascriptInterface
import android.webkit.WebView
import org.json.JSONArray
import org.json.JSONObject
import java.nio.charset.Charset

/**
 * Brücke zwischen Web (static/nfc-android.js, "WZNative") und der nativen Android-NFC-API.
 * Ersetzt Web NFC: kein HTTPS und kein Zertifikat nötig.
 */
class NfcBridge(private val activity: Activity, private val web: WebView, private val onToken: (String) -> Unit = {}) {
    private val adapter: NfcAdapter? = NfcAdapter.getDefaultAdapter(activity)
    @Volatile private var scanning = false
    @Volatile private var writeId: Int = -1
    @Volatile private var writeMsg: NdefMessage? = null
    @Volatile private var lastTag: Tag? = null

    fun resume() {
        val a = adapter ?: return
        if (!a.isEnabled) return
        val flags = NfcAdapter.FLAG_READER_NFC_A or NfcAdapter.FLAG_READER_NFC_B or NfcAdapter.FLAG_READER_NFC_F or NfcAdapter.FLAG_READER_NFC_V
        a.enableReaderMode(activity, { onTag(it) }, flags, null)
    }

    fun pause() {
        adapter?.disableReaderMode(activity)
    }

    // ---------- Aufrufe aus JavaScript ----------
    @JavascriptInterface fun nfcEnabled(): Boolean = adapter?.isEnabled == true
    @JavascriptInterface fun startScan() { scanning = true }
    @JavascriptInterface fun stopScan() { scanning = false }
    @JavascriptInterface fun cancelWrite(id: Int) { if (writeId == id) { writeId = -1; writeMsg = null } }

    @JavascriptInterface
    fun write(id: Int, recordsJson: String) {
        try {
            val arr = JSONArray(recordsJson)
            val records = (0 until arr.length()).map { toRecord(arr.getJSONObject(it)) }
            writeMsg = NdefMessage(records.toTypedArray())
            writeId = id
        } catch (e: Exception) {
            result(id, false, "SyntaxError", e.message ?: "Ungültige Daten")
        }
    }

    @JavascriptInterface
    fun makeReadOnly(id: Int) {
        val tag = lastTag
        Thread {
            try {
                val ndef = Ndef.get(tag ?: throw IllegalStateException("Kein Sticker in Reichweite"))
                    ?: throw IllegalStateException("Sticker kennt kein NDEF")
                ndef.connect()
                try {
                    if (!ndef.canMakeReadOnly()) throw UnsupportedOperationException("Dieser Chip kann nicht schreibgeschützt werden")
                    if (!ndef.makeReadOnly()) throw java.io.IOException("Schreibschutz nicht gesetzt")
                } finally { ndef.close() }
                result(id, true, "", "")
            } catch (e: UnsupportedOperationException) {
                result(id, false, "NotSupportedError", e.message ?: "")
            } catch (e: Exception) {
                result(id, false, "NetworkError", e.message ?: e.toString())
            }
        }.start()
    }

    // ---------- Sticker erkannt (Binder-Thread, Blockieren ist hier erlaubt) ----------
    private fun onTag(tag: Tag) {
        lastTag = tag
        val id = writeId
        val msg = writeMsg
        if (id >= 0 && msg != null) {
            writeId = -1; writeMsg = null
            try {
                writeTag(tag, msg)
                buzz()
                result(id, true, "", "")
            } catch (e: ReadOnlyException) {
                result(id, false, "NotAllowedError", "Sticker ist schreibgeschützt")
            } catch (e: Exception) {
                result(id, false, "NetworkError", e.message ?: e.toString())
            }
        } else if (scanning) {
            readTag(tag)
        } else {
            openScanned(tag)
        }
    }

    /** App im Vordergrund, kein Lesen/Schreiben aktiv: Sticker mit …/t/<Token> öffnet den Token lokal (Host der URL egal). */
    private fun openScanned(tag: Tag) {
        val ndef = Ndef.get(tag) ?: return
        try {
            ndef.connect()
            val rec = (ndef.ndefMessage ?: ndef.cachedNdefMessage)?.records?.firstNotNullOfOrNull { it.toUri() } ?: return
            val seg = rec.pathSegments
            if (seg.size >= 2 && seg[0] == "t") {
                buzz()
                onToken(seg[1])
            }
        } catch (_: Exception) {
        } finally { runCatching { ndef.close() } }
    }

    private class ReadOnlyException : Exception()

    private fun writeTag(tag: Tag, msg: NdefMessage) {
        val ndef = Ndef.get(tag)
        if (ndef != null) {
            ndef.connect()
            try {
                if (!ndef.isWritable) throw ReadOnlyException()
                if (msg.toByteArray().size > ndef.maxSize) throw java.io.IOException("Zu viele Daten für den Sticker (${ndef.maxSize} Byte)")
                ndef.writeNdefMessage(msg)
            } finally { runCatching { ndef.close() } }
            return
        }
        val fmt = NdefFormatable.get(tag) ?: throw java.io.IOException("Dieser Chip kann nicht mit NDEF beschrieben werden")
        fmt.connect()
        try { fmt.format(msg) } finally { runCatching { fmt.close() } }
    }

    private fun readTag(tag: Tag) {
        val uid = tag.id.joinToString(":") { "%02x".format(it) }
        val info = JSONObject().put("tech", JSONArray(tag.techList.map { it.substringAfterLast('.') }))
        val recs = JSONArray()
        val ndef = Ndef.get(tag)
        try {
            if (ndef != null) {
                ndef.connect()
                info.put("type", prettyType(ndef.type)).put("maxSize", ndef.maxSize)
                    .put("writable", ndef.isWritable).put("canLock", ndef.canMakeReadOnly())
                (ndef.ndefMessage ?: ndef.cachedNdefMessage)?.records?.forEach { recs.put(fromRecord(it)) }
            } else {
                info.put("type", if (NdefFormatable.get(tag) != null) "unformatiert (NDEF möglich)" else "kein NDEF-Chip")
                    .put("maxSize", 0).put("writable", true).put("canLock", false)
            }
        } catch (e: Exception) {
            js("window.__wzNfc && window.__wzNfc.readingError()")
            return
        } finally { runCatching { ndef?.close() } }
        buzz()
        val ev = JSONObject().put("serialNumber", uid).put("records", recs).put("info", info)
        js("window.__wzNfc && window.__wzNfc.reading(${ev})")
    }

    private fun prettyType(t: String) = when (t) {
        Ndef.NFC_FORUM_TYPE_2 -> "NFC Forum Typ 2 (z. B. NTAG21x)"
        Ndef.NFC_FORUM_TYPE_1 -> "NFC Forum Typ 1"
        Ndef.NFC_FORUM_TYPE_3 -> "NFC Forum Typ 3"
        Ndef.NFC_FORUM_TYPE_4 -> "NFC Forum Typ 4"
        else -> t
    }

    private fun fromRecord(r: NdefRecord): JSONObject {
        val o = JSONObject()
        fun data(b: ByteArray) = o.put("data", Base64.encodeToString(b, Base64.NO_WRAP))
        when {
            r.tnf == NdefRecord.TNF_EMPTY -> o.put("recordType", "empty")
            r.tnf == NdefRecord.TNF_WELL_KNOWN && r.type.contentEquals(NdefRecord.RTD_URI) -> {
                o.put("recordType", "url"); data((r.toUri()?.toString() ?: "").toByteArray(Charsets.UTF_8))
            }
            r.tnf == NdefRecord.TNF_WELL_KNOWN && r.type.contentEquals(NdefRecord.RTD_TEXT) && r.payload.isNotEmpty() -> {
                val st = r.payload[0].toInt()
                val langLen = st and 0x3F
                val enc = if (st and 0x80 == 0) "utf-8" else "utf-16"
                o.put("recordType", "text").put("encoding", enc)
                    .put("lang", String(r.payload, 1, langLen, Charsets.US_ASCII))
                data(r.payload.copyOfRange(1 + langLen, r.payload.size))
            }
            r.tnf == NdefRecord.TNF_MIME_MEDIA -> { o.put("recordType", "mime").put("mediaType", String(r.type, Charsets.US_ASCII)); data(r.payload) }
            else -> { o.put("recordType", "unknown"); data(r.payload) }
        }
        return o
    }

    private fun toRecord(o: JSONObject): NdefRecord {
        val data = if (o.isNull("data")) null else o.getString("data")
        return when (val t = o.getString("recordType")) {
            "url" -> NdefRecord.createUri(data ?: throw IllegalArgumentException("URL fehlt"))
            "text" -> NdefRecord.createTextRecord(if (o.isNull("lang")) "de" else o.getString("lang"), data ?: "")
            "mime" -> NdefRecord.createMime(o.getString("mediaType"), (data ?: "").toByteArray(Charset.forName("UTF-8")))
            "empty" -> NdefRecord(NdefRecord.TNF_EMPTY, null, null, null)
            else -> throw IllegalArgumentException("Eintragstyp $t wird nicht unterstützt")
        }
    }

    private fun result(id: Int, ok: Boolean, name: String, msg: String) {
        js("window.__wzNfc && window.__wzNfc.result($id,$ok,${JSONObject.quote(name)},${JSONObject.quote(msg)})")
    }

    private fun js(code: String) = web.post { web.evaluateJavascript(code, null) }

    @Suppress("DEPRECATION")
    private fun buzz() {
        val v = activity.getSystemService(Vibrator::class.java) ?: return
        v.vibrate(VibrationEffect.createOneShot(80, VibrationEffect.DEFAULT_AMPLITUDE))
    }
}
