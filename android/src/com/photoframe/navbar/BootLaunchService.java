package com.photoframe.navbar;

import android.app.Service;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.net.Uri;
import android.os.IBinder;

public final class BootLaunchService extends Service {
  static final String FIREFOX = "org.mozilla.firefox";
  private volatile boolean stopped;

  @Override
  public int onStartCommand(Intent intent, int flags, int startId) {
    new Thread(() -> {
      SharedPreferences prefs = getSharedPreferences("navbar", MODE_PRIVATE);
      String url = prefs.getString("ha_url", BootReceiver.DEFAULT_HA_URL);
      for (int i = 0; i < 60 && !stopped; i++) {
        if (isNetworkConnected()) break;
        try {
          Thread.sleep(1000);
        } catch (InterruptedException e) {
          break;
        }
      }
      if (!stopped) {
        Intent homeHq = getPackageManager().getLaunchIntentForPackage("com.wesbos.homehq");
        if (homeHq != null) {
          try {
            startActivity(homeHq.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            stopSelf(startId);
            return;
          } catch (ActivityNotFoundException ignored) {}
        }
      }
      if (!stopped && NavValidation.isValidHttpUrl(url)) {
        Intent view = new Intent(Intent.ACTION_VIEW, Uri.parse(url))
            .setPackage(FIREFOX)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
          startActivity(view);
        } catch (ActivityNotFoundException e) {
          try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
          } catch (ActivityNotFoundException ignored) {}
        }
      }
      stopSelf(startId);
    }, "ha-boot-launch").start();
    return START_NOT_STICKY;
  }

  private boolean isNetworkConnected() {
    ConnectivityManager cm = (ConnectivityManager) getSystemService(CONNECTIVITY_SERVICE);
    NetworkInfo info = cm == null ? null : cm.getActiveNetworkInfo();
    return info != null && info.isConnected();
  }

  @Override
  public void onDestroy() {
    stopped = true;
    super.onDestroy();
  }

  @Override
  public IBinder onBind(Intent intent) {
    return null;
  }
}
