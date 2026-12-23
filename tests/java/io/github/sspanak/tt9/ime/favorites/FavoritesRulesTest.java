package io.github.sspanak.tt9.ime.favorites;

public class FavoritesRulesTest {
	private static void check(boolean ok, String what) {
		if (!ok) throw new AssertionError(what);
	}

	public static void main(String[] args) {
		check(!FavoritesRules.mayOpen(null, "a.b", false), "nothing chosen opens nothing");
		check(!FavoritesRules.mayOpen("", "a.b", false), "an empty choice opens nothing");
		check(FavoritesRules.mayOpen("com.shomer.music", "a.b", false), "a chosen app opens");
		check(FavoritesRules.mayOpen("com.shomer.music", null, false), "also when the open app is unknown");
		check(!FavoritesRules.mayOpen("com.shomer.music", "com.shomer.music", false), "not when it is already open");
		check(!FavoritesRules.mayOpen("org.example.web", "a.b", true), "never a browser");
		for (String never : new String[]{"com.android.settings", "com.android.chrome", "com.android.documentsui", "com.mediatek.engineermode"}) {
			check(!FavoritesRules.mayOpen(never, "a.b", false), never + " must never open");
		}
		System.out.println("FavoritesRulesTest passed");
	}
}
