package de.weihnachtszauber.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.wifi.WifiManager
import android.os.IBinder
import android.os.PowerManager
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File

/** Läuft als Vordergrunddienst, damit der Python-Server auch bei ausgeschaltetem Bildschirm erreichbar bleibt. */
class ServerService : Service() {
    private var thread: Thread? = null
    private var wake: PowerManager.WakeLock? = null
    private var wifi: WifiManager.WifiLock? = null

    override fun onBind(i: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopSelf()
            return START_NOT_STICKY
        }
        startForeground(1, notification(), ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        if (thread == null) {
            running = true
            val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
            wake = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "weihnachtszauber:server").apply { acquire() }
            val wm = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
            wifi = wm.createWifiLock(WifiManager.WIFI_MODE_FULL_LOW_LATENCY, "weihnachtszauber:wifi").apply { acquire() }
            thread = Thread {
                try {
                    if (!Python.isStarted()) Python.start(AndroidPlatform(applicationContext))
                    val data = File(filesDir, "data").apply { mkdirs() }.absolutePath
                    Python.getInstance().getModule("android_main").callAttr("run", data, Config.PORT, applicationInfo.sourceDir)
                } catch (e: Throwable) {
                    lastError = e.toString()
                }
                running = false
            }.apply { name = "wz-server"; start() }
        }
        return START_STICKY
    }

    override fun onDestroy() {
        try { if (Python.isStarted()) Python.getInstance().getModule("android_main").callAttr("stop") } catch (_: Throwable) {}
        thread = null
        wake?.takeIf { it.isHeld }?.release()
        wifi?.takeIf { it.isHeld }?.release()
        super.onDestroy()
    }

    private fun notification(): Notification {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel("server", "Server", NotificationManager.IMPORTANCE_LOW))
        val open = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        val stop = PendingIntent.getService(this, 1, Intent(this, ServerService::class.java).setAction(ACTION_STOP), PendingIntent.FLAG_IMMUTABLE)
        return Notification.Builder(this, "server")
            .setContentTitle("Weihnachtszauber-Server läuft")
            .setContentText("Sticker scannen ruft diesen Server im WLAN auf.")
            .setSmallIcon(android.R.drawable.ic_lock_silent_mode_off)
            .setContentIntent(open)
            .addAction(Notification.Action.Builder(0, "Beenden", stop).build())
            .setOngoing(true)
            .build()
    }

    companion object {
        const val ACTION_STOP = "de.weihnachtszauber.app.STOP"
        @Volatile var running = false
        @Volatile var lastError: String? = null
    }
}
