package io.github.sspanak.tt9.preferences.screens.deleteWords;

final class WordResultCountTest {
	private static void expect(WordResultCount count, int visible, long total) {
		if (count.visible() != visible || count.total() != total) throw new AssertionError();
	}
	public static void main(String[] args) {
		WordResultCount count = new WordResultCount();
		count.setTotal(12);
		count.setVisible(2);
		expect(count, 2, 12);
		count.removed();
		expect(count, 1, 11);
		count.removed();
		expect(count, 0, 10);
		count.setTotal(0);
		count.removed();
		expect(count, 0, 0);
		System.out.println("4 word result count assertions passed");
	}
}
