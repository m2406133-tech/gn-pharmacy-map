"""tools/licdata.py 시험. 실행: python -m unittest discover -s tests -p "test_*.py" """
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import licdata as L


def rec(n, a, st='영업/정상', o='2020-01-01', c='', t='', no=None, up='2026-12-05 21:30:00'):
    return {'BPLC_NM': n, 'ROAD_NM_ADDR': a, 'LOTNO_ADDR': '', 'TELNO': t, 'SALS_STTS_NM': st,
            'LCPMT_YMD': o, 'CLSBIZ_YMD': c, 'MNG_NO': no or n + a + o, 'DAT_UPDT_PNT': up,
            'CRD_INFO_X': '300000.0', 'CRD_INFO_Y': '180000.0', 'PMCY_SALS_AREA': '50'}


ROW = {'n': '아이맘약국', 'a': '경상남도 거제시 거제중앙로 1, 1층 (상동동)', 't': '055-111-2222'}


class Status(unittest.TestCase):
    def test_open_record_wins(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '폐업', c='2019-05-01'),
                rec('아이맘약국', '경상남도 거제시 거제중앙로 1, 2층')]
        self.assertIsNone(L.status(L.records_of(ROW, L.Index(recs))))

    def test_closed_gives_date(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1 (상동동)', '폐업', c='2026-07-10')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '2026-07-10')

    def test_cancelled_counts_as_closed(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '취소/말소/만료/정지/중지', c='2026-08-01')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '2026-08-01')

    def test_suspended(self):
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '휴업')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '휴업')

    def test_latest_record_decides(self):
        # 2015년에 폐업한 옛 기록보다 2022년에 다시 연 뒤 휴업한 기록이 최근이다
        recs = [rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '폐업', o='2010-01-01', c='2015-03-01'),
                rec('아이맘약국', '경상남도 거제시 거제중앙로 1', '휴업', o='2022-01-01')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '휴업')

    def test_closure_before_opening_is_predecessor(self):
        recs = [rec('하나로약국', 'a', st='폐업', c='2017-07-12')]
        self.assertIsNone(L.status(recs, opened='2017-07-12'))
        self.assertEqual(L.status(recs, opened='2017-07-11'), '2017-07-12')
        self.assertEqual(L.status(recs, opened=''), '2017-07-12')

    def test_not_found_is_open(self):
        self.assertEqual(L.records_of(ROW, L.Index([rec('다른약국', '경상남도 거제시 거제중앙로 1')])), [])
        self.assertIsNone(L.status([]))

    def test_found_by_phone(self):
        recs = [rec('새이름약국', '경상남도 거제시 거제중앙로 1', '폐업', c='2026-09-01', t='055-111-2222')]
        self.assertEqual(L.status(L.records_of(ROW, L.Index(recs))), '2026-09-01')

    def test_moved_lot_number_stays_open(self):
        # 진주 해동약국: 지도 주소(263번지)에는 옛 폐업 기록만 있고, 같은 시의 259번지에 영업 기록이 있다
        row = {'n': '해동약국', 'a': '경상남도 진주시 진주대로 263 (칠암동)', 't': ''}
        recs = [rec('해동약국', '경상남도 진주시 진주대로 263', '폐업', c='2001-01-01'),
                rec('해동약국', '경상남도 진주시 진주대로 259')]
        self.assertIsNone(L.status(L.records_of(row, L.Index(recs))))

    def test_same_name_other_city_ignored(self):
        recs = [rec('아이맘약국', '경상남도 김해시 김해대로 5', '폐업', c='2026-07-01')]
        self.assertEqual(L.records_of(ROW, L.Index(recs)), [])


class Helpers(unittest.TestCase):
    def test_best_prefers_open(self):
        a, b = rec('가', 'x', '폐업', c='2026-01-01'), rec('가', 'x')
        self.assertIs(L.best([a, b]), b)
        self.assertIsNone(L.best([]))

    def test_updated(self):
        lic = {'pharmacies': [rec('가', 'x', up='2026-12-05 21:30:12')], 'clinics': [rec('나', 'y', up='2026-11-01 10:00:00')],
               'hospitals': []}
        self.assertEqual(L.updated(lic), '2026-12-05')

    def test_is_new(self):
        self.assertTrue(L.is_new(rec('가', 'x', o='2026-08-01'), '2026-06-30'))
        self.assertFalse(L.is_new(rec('가', 'x', o='2026-06-30'), '2026-06-30'))
        self.assertFalse(L.is_new(rec('가', 'x', '폐업', o='2026-08-01', c='2026-10-01'), '2026-06-30'))
        self.assertFalse(L.is_new(dict(rec('가', 'x', o='2026-08-01'), CRD_INFO_X=''), '2026-06-30'))


if __name__ == '__main__':
    unittest.main()
