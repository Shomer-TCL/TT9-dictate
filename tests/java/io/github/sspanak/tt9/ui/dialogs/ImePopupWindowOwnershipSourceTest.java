package io.github.sspanak.tt9.ui.dialogs;

import java.nio.file.Files;
import java.nio.file.Path;

/** Source guard only: this does not open Android windows or reproduce the OS race. */
public final class ImePopupWindowOwnershipSourceTest {
	public static void main(String[] args) throws Exception {
		String builder = Files.readString(Path.of(args[0]));
		String fromIme = builder.substring(builder.indexOf("public Dialog showFromIme"));
		if (!fromIme.contains("IBinder token = view.getWindowToken()") ||
			!fromIme.contains("layout.token = token;") ||
			fromIme.split("getWindowToken\\(", -1).length != 2) {
			throw new AssertionError("IME popup must check and use the same window token");
		}
		if (!fromIme.contains("try {\n\t\t\tdialog.show();") ||
			!fromIme.contains("catch (WindowManager.BadTokenException e)") ||
			!fromIme.substring(fromIme.indexOf("catch (WindowManager.BadTokenException e)")).contains("return null;")) {
			throw new AssertionError("Detached window must use the existing no-popup path");
		}
		String chooser = Files.readString(Path.of(args[1]));
		if (!chooser.contains("if (!shown) close();\n\t\treturn shown;")) {
			throw new AssertionError("Language chooser must clear its staged state when no popup attaches");
		}
		System.out.println("3 IME popup window ownership source assertions passed");
	}
}
