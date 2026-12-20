package io.github.sspanak.tt9.ui;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.regex.Pattern;

/** Source guard for Android drawable ownership in the D-pad focus path. */
public final class LanguageFocusDrawableTest {
    public static void main(String[] args) throws Exception {
        String source = Files.readString(Path.of(args[0]));
        require(!Pattern.compile("\\bstatic\\s+Drawable\\s+highlightDrawable\\b").matcher(source).find(),
            "a Drawable can only have one View callback; do not share it between rows");
        require(source.contains("AppCompatResources.getDrawable(context, R.color.key_num_ripple)")
            && source.contains("highlight != null ? highlight.mutate() : null"),
            "use a row-local themed drawable with independent state");
        require(source.contains("setBackground(hasFocus() ? highlightDrawable : null)"),
            "focus binds the row-owned drawable and blur detaches it");
        System.out.println("3 language focus drawable ownership checks passed");
    }

    private static void require(boolean condition, String detail) {
        if (!condition) throw new AssertionError(detail);
    }
}
