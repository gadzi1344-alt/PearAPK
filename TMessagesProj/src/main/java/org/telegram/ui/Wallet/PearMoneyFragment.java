package org.telegram.ui.Wallet;

import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.view.View;
import android.widget.*;
import org.json.*;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.R;
import org.telegram.tgnet.tl.TL_toncenter;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import java.util.UUID;
import java.util.regex.Pattern;
import java.util.Locale;

public final class PearMoneyFragment extends BaseFragment {
    private TextView balance, status, history;
    private EditText recipient, amount;
    private Button send;
    private SharedPreferences prefs;
    private String key, uid;
    private boolean busy, valid, active;
    private int generation;
    private interface Reply { void accept(JSONObject value); }
    private final Runnable ticker = new Runnable() {
        public void run() { if (active && !isFinished) { reload(); AndroidUtilities.runOnUIThread(this, 5000); } }
    };
    private static String format(long n) { return String.format(Locale.US, "%d.%d GRAM", n / 10, n % 10); }
    private static JSONObject object(String k, Object v) {
        JSONObject o = new JSONObject(); try { o.put(k, v); } catch (JSONException e) { throw new IllegalArgumentException(e); } return o;
    }
    private TextView label(Context c, String text, int size) {
        TextView v = new TextView(c); v.setText(text); v.setTextSize(size); v.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteBlackText)); return v;
    }
    private void add(LinearLayout list, View v) {
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, -2); p.bottomMargin = AndroidUtilities.dp(12); list.addView(v, p);
    }
    @Override public View createView(Context context) {
        actionBar.setTitle("PearGram · Money");
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setActionBarMenuOnItemClick(new org.telegram.ui.ActionBar.ActionBar.ActionBarMenuOnItemClick() {
            @Override public void onItemClick(int id) { if (id == -1) finishFragment(); }
        });
        prefs = context.getSharedPreferences("pear_virtual_money", Context.MODE_PRIVATE);
        key = "pending_" + getUserConfig().getClientUserId();
        ScrollView scroll = new ScrollView(context);
        scroll.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        LinearLayout root = new LinearLayout(context); root.setOrientation(LinearLayout.VERTICAL);
        int pad = AndroidUtilities.dp(20); root.setPadding(pad,pad,pad,pad); scroll.addView(root);
        balance = label(context, "Загрузка баланса…", 28); balance.setTextColor(Color.WHITE);
        GradientDrawable bg = new GradientDrawable(); bg.setColor(0xff17664b); bg.setCornerRadius(AndroidUtilities.dp(16));
        balance.setBackground(bg); balance.setPadding(pad,pad,pad,pad); add(root,balance);
        add(root,label(context,"Виртуальный GRAM · общий баланс Fragment",14));
        Button funds = new Button(context); funds.setText("Пополнить"); add(root,funds);
        funds.setOnClickListener(v -> { try { context.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://peargram-fragment.duckdns.org/?tab=swap"))); } catch (Exception e) { status.setText("Не удалось открыть Fragment"); } });
        recipient = new EditText(context); recipient.setSingleLine(true); recipient.setHint("@username или ID"); add(root,recipient);
        amount = new EditText(context); amount.setSingleLine(true); amount.setHint("Сумма GRAM, например 1.5"); amount.setInputType(android.text.InputType.TYPE_CLASS_NUMBER | android.text.InputType.TYPE_NUMBER_FLAG_DECIMAL); add(root,amount);
        send = new Button(context); add(root,send); send.setOnClickListener(v -> resolve());
        status = label(context,"",14); add(root,status);
        Button refresh = new Button(context); refresh.setText("Обновить"); add(root,refresh); refresh.setOnClickListener(v -> reload());
        add(root,label(context,"История переводов",20)); history = label(context,"Загрузка…",16); add(root,history);
        fragmentView = scroll; controls(); reload(); return scroll;
    }
    @Override public void onResume() { super.onResume(); active = true; AndroidUtilities.cancelRunOnUIThread(ticker); ticker.run(); }
    @Override public void onPause() { active = false; AndroidUtilities.cancelRunOnUIThread(ticker); super.onPause(); }
    @Override public void onFragmentDestroy() { active = false; generation++; AndroidUtilities.cancelRunOnUIThread(ticker); super.onFragmentDestroy(); }
    private String pending() { return prefs.getString(key,""); }
    private void controls() {
        if (send == null) return;
        boolean retry = !pending().isEmpty(); send.setText(retry ? "Повторить незавершённый перевод" : "Перевести GRAM");
        send.setEnabled(valid && !busy); amount.setEnabled(!busy && !retry); recipient.setEnabled(!busy && !retry);
    }
    private void call(String op, JSONObject payload, Reply reply) {
        int g = ++generation;
        TL_toncenter.performApiRequest req = new TL_toncenter.performApiRequest();
        req.endpoint = "/peargram/v1/money/" + op;
        req.post = payload != null; req.payload = payload == null ? null : payload.toString();
        getConnectionsManager().sendRequest(req, (result,error) -> AndroidUtilities.runOnUIThread(() -> {
            if (isFinished || generation != g) return;
            generation++;
            JSONObject body = new JSONObject();
            try { if (error == null && result instanceof TL_toncenter.apiResponse) body = new JSONObject(((TL_toncenter.apiResponse) result).response.data); } catch (Exception ignored) {}
            reply.accept(body);
        }));
        AndroidUtilities.runOnUIThread(() -> { if (!isFinished && generation == g) { generation++; reply.accept(new JSONObject()); } }, 20000);
    }
    private void reload() {
        if (balance == null || busy || isFinished) return;
        busy = true; controls();
        call("state",null,v -> {
            long n = v.optLong("balance_tenths",-1);
            uid = v.optString("user_id","");
            valid = v.optBoolean("ok") && n >= 0 && uid.equals(Long.toString(getUserConfig().getClientUserId())) && "virtual".equals(v.optString("mode")) && "GRAM".equals(v.optString("currency"));
            if (!valid) { balance.setText("Баланс недоступен"); busy=false; controls(); return; }
            balance.setText(format(n));
            call("history",null,h -> {
                JSONArray rows = h.optJSONArray("data");
                if (h.optBoolean("ok") && rows != null) {
                    StringBuilder b = new StringBuilder();
                    for (int i=0;i<rows.length();i++) {
                        JSONObject row=rows.optJSONObject(i); if(row==null) continue;
                        b.append(uid.equals(row.optString("sender")) ? "−" : "+").append(format(row.optLong("tenths"))).append(" · ").append(row.optString("name")).append("\n").append(row.optString("created_at")).append("\n\n");
                    }
                    history.setText(b.length()==0 ? "Переводов пока нет" : b.toString());
                } else history.setText("История временно недоступна");
                busy=false; controls();
            });
        });
    }
    private void resolve() {
        if (busy || !valid) return;
        if (!pending().isEmpty()) { try { transfer(new JSONObject(pending())); } catch (JSONException e) { status.setText("Незавершённый запрос повреждён"); } return; }
        String who = recipient.getText().toString().trim();
        String a = amount.getText().toString().trim().replace(',','.');
        if (who.isEmpty() || !Pattern.matches("[0-9]{1,6}(\\.[0-9])?",a)) { status.setText("Укажите получателя и сумму"); return; }
        long n;
        try { n = new java.math.BigDecimal(a).movePointRight(1).longValueExact(); } catch (Exception e) { return; }
        if (n<1 || n>1000000) { status.setText("Сумма от 0.1 до 100000 GRAM"); return; }
        busy=true; controls();
        call("resolve",object("username",who),v -> {
            JSONObject peer=v.optJSONObject("data"); String id=peer==null ? "" : peer.optString("id");
            if (!v.optBoolean("ok") || id.isEmpty() || id.equals(uid) || getParentActivity()==null) { busy=false; controls(); status.setText("Получатель не найден"); return; }
            AlertDialog dialog = new AlertDialog.Builder(getParentActivity()).setTitle("Подтверждение перевода")
                .setMessage(format(n)+" → "+peer.optString("name")+" (@"+peer.optString("username")+", ID "+id+")")
                .setNegativeButton("Отмена",null).setPositiveButton("Перевести",(d,w) -> {
                    if (isFinished) return;
                    JSONObject raw=object("recipient_id",id);
                    try { raw.put("tenths",n); raw.put("request_id",UUID.randomUUID().toString().replace("-","")); } catch(JSONException e) { return; }
                    if (!prefs.edit().putString(key,raw.toString()).commit()) { status.setText("Не удалось сохранить запрос"); return; }
                    transfer(raw);
                }).create();
            dialog.setOnDismissListener(d -> { if (pending().isEmpty()) { busy=false; controls(); } });
            dialog.show();
        });
    }
    private void transfer(JSONObject raw) {
        busy=true; controls();
        call("send",raw,v -> {
            JSONObject data=v.optJSONObject("data"); boolean ok=v.optBoolean("ok") && data!=null && data.optBoolean("ok");
            int code=v.optInt("status");
            if (ok || code==400 || code==403 || code==409) {
                prefs.edit().remove(key).commit();
                status.setText(ok ? "Перевод выполнен" : data==null ? "Перевод отклонён" : data.optString("error"));
                if (ok) amount.setText("");
            } else status.setText("Результат неизвестен. Повторите тот же запрос — двойного списания не будет.");
            busy=false; controls(); reload();
        });
    }
}
