import unittest

from offline_progress_outbox import merge_progress, remotely_confirmed


A="## 2026-12-12 01:38（北京时间）\n\n- 第一条。"
B="## 2026-12-12 02:38（北京时间）\n\n- 第二条。"


class ProgressOutboxTests(unittest.TestCase):
    def test_append_only_missing_and_rerun_is_idempotent(self):
        original="# 开发日志\n\n"+A+"\n"
        pending=A+"\n\n"+B+"\n"
        merged=merge_progress(original,pending)
        self.assertEqual(merged,original+"\n"+B+"\n")
        self.assertEqual(merge_progress(merged,pending),merged)
        self.assertEqual(remotely_confirmed(original,pending),("2026-12-12 01:38",))
        self.assertEqual(len(remotely_confirmed(merged,pending)),2)

    def test_stop_conflicts_duplicates_and_unrecognized_pending(self):
        for pending in (A.replace("第一条","替换"), A+"\n\n"+A, "没有可核对的日期", "header\n"+A):
            with self.subTest(pending=pending), self.assertRaises(ValueError):
                merge_progress(A,pending)
