package com.photoframe.navbar;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

public final class BootReceiver extends BroadcastReceiver {
  static final String DEFAULT_HA_URL = "https://ha.home.eth1c.ch";

  @Override
  public void onReceive(Context context, Intent intent) {
    if (intent == null || !Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) return;
    context.startService(new Intent(context, PowerControlService.class));
    PowerScheduler.applySchedule(context);
    SharedPreferences prefs = context.getSharedPreferences("navbar", Context.MODE_PRIVATE);
    if (prefs.getBoolean("boot_open_ha", true)) {
      context.startService(new Intent(context, BootLaunchService.class));
    }
  }
}
