import unittest
from src.shared_item_return_board import ValidationError,analyze,markdown,parse
class LendingTests(unittest.TestCase):
 def loans(self):return parse({"loans":[{"id":"a","item":"Дрель","borrower":"И","lent_on":"2026-08-01","due_on":"2026-08-19","returned_on":None},{"id":"b","item":"Книга","borrower":"О","lent_on":"2026-08-10","due_on":"2026-08-24","returned_on":None},{"id":"c","item":"Лестница","borrower":"Р","lent_on":"2026-08-01","due_on":"2026-08-10","returned_on":"2026-08-09"}]})
 def test_separates_returned(self):self.assertEqual(analyze(self.loans(),"2026-08-20")["summary"]["active"],2)
 def test_marks_overdue(self):self.assertEqual(analyze(self.loans(),"2026-08-20")["summary"]["overdue"],1)
 def test_marks_due_soon(self):self.assertEqual(analyze(self.loans(),"2026-08-20",5)["summary"]["due_soon"],1)
 def test_rejects_inverted_dates(self):
  with self.assertRaises(ValidationError):parse({"loans":[{"id":"x","item":"A","borrower":"B","lent_on":"2026-08-20","due_on":"2026-08-19","returned_on":None}]})
 def test_markdown_has_borrower(self):self.assertIn("Получатель",markdown(analyze(self.loans(),"2026-08-20")))
if __name__=="__main__":unittest.main()
