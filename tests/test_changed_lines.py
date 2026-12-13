from patch_ai.changed_lines import changed_lines


def test_reads_added_lines_and_skips_deletions():
    diff = "+++ b/app.py\n@@ -1 +1,2 @@\n@@ -9,2 +8,0 @@\n@@ -20 +20 @@\n"
    assert changed_lines(diff) == {"app.py": {1, 2, 20}}
