package dev.lab.fixture;

import android.app.Activity;
import android.os.Bundle;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {
    private TextView status;
    private EditText note;
    private CheckBox remember;

    @Override
    public void onCreate(Bundle saved) {
        super.onCreate(saved);
        int pad = (int) (24 * getResources().getDisplayMetrics().density);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(pad, pad, pad, pad);

        TextView title = new TextView(this);
        title.setText("Lab Fixture");
        title.setTextSize(22);
        root.addView(title);

        status = new TextView(this);
        status.setText("BEFORE");
        status.setTextSize(18);
        status.setContentDescription("Status");
        root.addView(status, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        note = new EditText(this);
        note.setHint("Type a note");
        note.setContentDescription("Note");
        root.addView(note);

        remember = new CheckBox(this);
        remember.setText("Remember state");
        remember.setContentDescription("Remember");
        root.addView(remember);

        Button apply = new Button(this);
        apply.setText("Apply");
        apply.setContentDescription("Apply");
        apply.setOnClickListener(v -> {
            CharSequence typed = note.getText();
            status.setText("AFTER: " + (typed.length() > 0 ? typed.toString() : "no note"));
        });
        root.addView(apply);

        Button reset = new Button(this);
        reset.setText("Reset");
        reset.setContentDescription("Reset");
        reset.setOnClickListener(v -> {
            note.setText("");
            remember.setChecked(false);
            status.setText("BEFORE");
        });
        root.addView(reset);

        setContentView(root);
    }
}
