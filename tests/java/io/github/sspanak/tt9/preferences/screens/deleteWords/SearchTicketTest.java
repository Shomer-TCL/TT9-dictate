package io.github.sspanak.tt9.preferences.screens.deleteWords;

final class SearchTicketTest {
	public static void main(String[] args) {
		SearchTicket gate = new SearchTicket();
		long firstA = gate.next();
		long b = gate.next();
		long secondA = gate.next();
		if (!gate.isCurrent(secondA)) throw new AssertionError("Latest results missing");
		if (gate.isCurrent(b)) throw new AssertionError("Stale results accepted");
		if (gate.isCurrent(firstA)) throw new AssertionError("Older request for same text accepted");
		System.out.println("3 latest search ownership assertions passed");
	}
}
