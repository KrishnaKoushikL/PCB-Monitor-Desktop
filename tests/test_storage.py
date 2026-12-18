import tempfile, unittest
from pathlib import Path
from storage import Storage, event_row, COLUMNS

class TestStorage(unittest.TestCase):
    def test_session_isolation_and_legacy(self):
        with tempfile.TemporaryDirectory() as d:
            st=Storage(Path(d)/'readings.db')
            st.add(dict(time='old',board=1,cmd=1,current='12',voltage='48',hex='legacy'))
            a,b=st.new_session(),st.new_session()
            e=dict(time='now',direction='TX',board='01',cmd='03',parameter='Current',
                   current='15.50',voltage='48.00',status='sent',source='COM21',adapter='USB',frame=1,
                   hex='66 01 03 02 08 06 0E 12 C0 00 00 00 00 99')
            st.add_events(a,[e]); st.add_events(b,[{**e,'direction':'RX','status':'reply'}])
            self.assertEqual(len(list(st.session_rows(a))),1)
            self.assertEqual(len(list(st.session_rows(b))),1)
            self.assertEqual(list(st.session_rows(a))[0]['direction'],'TX')
            self.assertEqual(list(st.session_rows(b))[0]['direction'],'RX')
            self.assertEqual(len(list(st.session_rows(st.new_session()))),0)
            self.assertEqual(len(event_row(list(st.session_rows(a))[0])),len(COLUMNS))
            self.assertEqual(st.history()[0]['time'],'old')
            st.db.close()
    def test_bad_frame_no_structured_fields(self):
        e=dict(time='now',direction='SYS',board='',cmd='',parameter='',current='',voltage='',
               status='noise',source='COM21',adapter='USB',frame=0,hex=' '.join(['AA']*14))
        row=event_row(e)
        self.assertEqual(row[10:24],['']*14)

