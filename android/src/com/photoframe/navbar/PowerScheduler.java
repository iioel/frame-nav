package com.photoframe.navbar;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.PowerManager;
import android.provider.Settings;
import java.io.IOException;

/** Manages screen sleep/wake, brightness, and daily RTC_WAKEUP alarms. */
final class PowerScheduler {
  static final String ACTION_SLEEP = "com.photoframe.navbar.ACTION_SLEEP";
  static final String ACTION_WAKE = "com.photoframe.navbar.ACTION_WAKE";
  private static final int REQ_SLEEP = 101;
  private static final int REQ_WAKE = 102;

  private PowerScheduler() {}

  static SharedPreferences prefs(Context ctx) {
    return ctx.getSharedPreferences("navbar", Context.MODE_PRIVATE);
  }

  static void applySchedule(Context ctx) {
    SharedPreferences p = prefs(ctx);
    boolean enabled = p.getBoolean("schedule_enabled", false);
    String sleepTime = p.getString("sleep_time", "");
    String wakeTime = p.getString("wake_time", "");

    AlarmManager am = (AlarmManager) ctx.getSystemService(Context.ALARM_SERVICE);
    if (am == null) return;

    PendingIntent piSleep = alarmIntent(ctx, ACTION_SLEEP, REQ_SLEEP);
    PendingIntent piWake = alarmIntent(ctx, ACTION_WAKE, REQ_WAKE);
    am.cancel(piSleep);
    am.cancel(piWake);

    if (!enabled) {
      p.edit().putLong("next_sleep_ms", 0L).putLong("next_wake_ms", 0L).apply();
      return;
    }

    long now = System.currentTimeMillis();
    long nextSleep = NavValidation.nextTriggerMillis(sleepTime, now);
    long nextWake = NavValidation.nextTriggerMillis(wakeTime, now);
    if (nextSleep > 0L) {
      am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, nextSleep, piSleep);
    }
    if (nextWake > 0L) {
      am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, nextWake, piWake);
    }
    p.edit().putLong("next_sleep_ms", nextSleep).putLong("next_wake_ms", nextWake).apply();
  }

  private static PendingIntent alarmIntent(Context ctx, String action, int reqCode) {
    Intent i = new Intent(ctx, PowerAlarmReceiver.class).setAction(action);
    return PendingIntent.getBroadcast(ctx, reqCode, i, PendingIntent.FLAG_UPDATE_CURRENT);
  }

  static boolean doSleep() {
    return runSu("input keyevent 223");
  }

  @SuppressWarnings("deprecation")
  static boolean doWake(Context ctx) {
    PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
    PowerManager.WakeLock wl = null;
    if (pm != null) {
      wl = pm.newWakeLock(
          PowerManager.SCREEN_BRIGHT_WAKE_LOCK
              | PowerManager.ACQUIRE_CAUSES_WAKEUP
              | PowerManager.ON_AFTER_RELEASE,
          "FrameNav:Wake");
      wl.acquire(5000L);
    }
    boolean ok = runSu("input keyevent 224");
    if (wl != null && wl.isHeld()) {
      try {
        wl.release();
      } catch (RuntimeException ignored) {}
    }
    return ok;
  }

  static boolean setBrightness(int value) {
    if (!NavValidation.isValidBrightness(value)) return false;
    // Validated integer only; no untrusted shell interpolation.
    return runSu("settings put system screen_brightness " + value
        + " && echo " + value + " > /sys/class/backlight/rk28_bl/brightness");
  }

  static int getBrightness(Context ctx) {
    return Settings.System.getInt(ctx.getContentResolver(), Settings.System.SCREEN_BRIGHTNESS, -1);
  }

  @SuppressWarnings("deprecation")
  static boolean isInteractive(Context ctx) {
    PowerManager pm = (PowerManager) ctx.getSystemService(Context.POWER_SERVICE);
    return pm != null && pm.isInteractive();
  }

  private static boolean runSu(String cmd) {
    try {
      Process proc = new ProcessBuilder("su", "-c", cmd).redirectErrorStream(true).start();
      return proc.waitFor() == 0;
    } catch (IOException | InterruptedException e) {
      return false;
    }
  }
}
