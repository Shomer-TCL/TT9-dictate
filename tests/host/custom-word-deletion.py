#!/usr/bin/env python3
"""Synthetic in-memory SQLite for the Java deletion predicates, plus source-flow checks."""
import re
import sqlite3
import sys
from pathlib import Path

source = Path(sys.argv[1]) / 'app/src/main/java/io/github/sspanak/tt9'

def load(relative):
    return (source / relative).read_text(encoding='utf-8')

def check(condition, message):
    if not condition:
        raise AssertionError(message)

raw = load('db/sqlite/DeleteOps.java')
match = re.search(r'String match = "([^"]+)";', raw)
check(match is not None, 'custom deletion must identify the selected row, language and word')
match = match.group(1)
check(match == 'id = ? AND langId = ? AND word = ?', 'wrong exact metadata predicate')
check('String[] args = { String.valueOf(wordId), String.valueOf(languageId), word };' in raw, 'wrong bound argument order')
words_clause = re.search(
    r'db.delete\(Tables.getWords\(languageId\), "([^"]+)"\s*\+ Tables.CUSTOM_WORDS \+ " WHERE " \+ match \+ "\)", args\);',
    raw,
)
check(words_clause is not None, 'words table must use the exact custom metadata subquery')
words_clause = words_clause.group(1) + 'custom_words WHERE ' + match + ')'
check('return db.delete(Tables.CUSTOM_WORDS, match, args) > 0;' in raw, 'success must depend on deleted metadata')

db = sqlite3.connect(':memory:')
db.executescript('''
CREATE TABLE custom_words (id INTEGER PRIMARY KEY, langId INTEGER NOT NULL, word TEXT NOT NULL);
CREATE TABLE words_1 (position INTEGER NOT NULL, word TEXT NOT NULL);
CREATE TABLE words_2 (position INTEGER NOT NULL, word TEXT NOT NULL);
INSERT INTO custom_words VALUES (10,1,'alpha'), (11,1,'alpha'), (12,2,'alpha'), (13,1,'beta');
INSERT INTO words_1 VALUES (-10,'alpha'), (-11,'alpha'), (21,'alpha'), (-13,'beta');
INSERT INTO words_2 VALUES (-12,'alpha');
''')

def remove(word_id, language_id, word):
    check(language_id in (1, 2), 'fixture language only')
    args = (word_id, language_id, word)
    try:
        with db:
            db.execute('DELETE FROM words_' + str(language_id) + ' WHERE ' + words_clause, args)
            return db.execute('DELETE FROM custom_words WHERE ' + match, args).rowcount > 0
    except sqlite3.DatabaseError:
        return False

check(not remove(10, 2, 'alpha'), 'stale/wrong language row must not succeed')
check(not remove(10, 1, 'beta'), 'wrong word must not succeed')
check(remove(10, 1, 'alpha'), 'selected exact custom row should delete')
check(db.execute('SELECT id FROM custom_words ORDER BY id').fetchall() == [(11,), (12,), (13,)],
      'must retain duplicate spelling in the same and other languages')
check(db.execute("SELECT position FROM words_1 WHERE word='alpha' ORDER BY position").fetchall() == [(-11,), (21,)],
      'must retain a separate custom and built-in spelling')
check(db.execute('SELECT position FROM words_2').fetchall() == [(-12,)], 'different language dictionary must remain unchanged')
check(not remove(10, 1, 'alpha'), 'already-missing row must not be reported as newly removed')
db.executescript("CREATE TRIGGER fail BEFORE DELETE ON custom_words WHEN old.id=13 BEGIN SELECT RAISE(ABORT, 'synthetic fault'); END;")
check(not remove(13, 1, 'beta'), 'failed transaction must not succeed')
check(db.execute('SELECT position FROM words_1 WHERE position=-13').fetchall() == [(-13,)], 'rollback must retain dictionary row')
check(db.execute('SELECT id FROM custom_words WHERE id=13').fetchall() == [(13,)], 'rollback must retain metadata')

read = load('db/sqlite/ReadOps.java')
store = load('db/words/WordStore.java')
flow = load('db/DataStore.java')
row = load('preferences/screens/deleteWords/PreferenceDeletableWord.java')
check(re.search(r'new String\[\]\{"word", "sequence", "langId", "id"\}', read) and 'cursor.getLong(3)' in read, 'read must carry row identity')
check(re.search(r'boolean removed = DeleteOps\.deleteCustomWord\(.*\);\s*sqlite.finishTransaction\(\);\s*return removed;',store), 'store must return only after commit')
check(re.search(r'public boolean removeCustomWord.*?catch \(Exception e\).*?sqlite.failTransaction\(\);.*?return false;',store, re.S), 'store must return failure after rollback')
check('notification.accept(words.removeCustomWord(language, wordId, word))' in flow, 'async callback must carry outcome')
check('this.wordId = word.id;' in row and 'this::onWordDeleted, language, wordId, word' in row, 'confirmed row identity must reach the store')
check(re.search(r'if \(removed\) \{\s*deleteSelf\(\);\s*\} else \{\s*UI.toast\(getContext\(\), R.string.delete_words_deletion_failed\);',row), 'failure must not remove UI row or announce success')
print('Synthetic SQLite exact-row/language, built-in preservation, stale/rollback, and source-outcome checks passed.')
