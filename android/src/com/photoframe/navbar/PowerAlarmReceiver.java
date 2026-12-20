package com.photoframe.navbar;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public final class PowerAlarmReceiver extends BroadcastReceiver {
  @Override
  public void onReceive(Context context, Intent intent) {
    if (intent == null) return;
    String action = intent.getAction();
    if (PowerScheduler.ACTION_SLEEP.equals(action)) {
      PowerScheduler.doSleep();
      PowerScheduler.applySchedule(context);
    } else if (PowerScheduler.ACTION_WAKE.equals(action)) {
      PowerScheduler.doWake(context);
      PowerScheduler.applySchedule(context);
    }
  }
}
