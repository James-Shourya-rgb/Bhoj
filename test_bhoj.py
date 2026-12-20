import unittest
import server as app

class TestBhoj(unittest.TestCase):
    def test_service(self):
        s=app.start()
        self.assertEqual(app.forecast(s)['dishes'][0]['need'],75)
        for _ in range(6):
            s=app.change(s,dict(op='advance'))
            f=app.forecast(s)
            self.assertTrue(s['diners']<=s['history'][-1]<=f['total']<=500)
            for d in f['dishes']:
                self.assertTrue(0<=d['served']<=d['made'])
        self.assertEqual(f['total'],421)
        with self.assertRaises(ValueError): app.change(s,dict(op='advance'))

    def test_limits(self):
        s=app.start(False,'Test',2)
        for op in ['diners','served']:
            with self.assertRaises(ValueError): app.change(s,dict(op=op,index=0,count=1))
        app.change(s,dict(op='arrival',code='BHOJ-001'))
        with self.assertRaises(ValueError): app.change(s,dict(op='arrival',code='BHOJ-001'))
        with self.assertRaises(ValueError): app.change(s,dict(op='arrival',count=2))
        app.change(s,dict(op='arrival',count=1))
        for op in ['made','diners','served']:
            app.change(s,dict(op=op,count=2,index=0))
        self.assertEqual(app.forecast(s)['dishes'][0]['need'],0)

    def test_stale(self):
        s=app.update(app.start(),None)
        with self.assertRaises(ValueError): app.update(s,dict(op='reset',version='old'))


    def test_impact(self):
        s=app.start()
        f=app.forecast(s)
        self.assertEqual(f['impact']['grams'],25150)
        self.assertEqual(f['impact']['plan']-f['impact']['expected'],7320)
        self.assertNotIn('need',s['dishes'][0])
        with self.assertRaises(ValueError): app.change(s,dict(op='finish',rows=[113,0,0,0]))
        app.change(s,dict(op='finish',rows=[10,0,0,1]))
        f=app.forecast(s)
        self.assertEqual(f['impact']['discarded'],1250)
        self.assertEqual(f['impact']['discardCost'],668)
        with self.assertRaises(ValueError): app.change(s,dict(op='advance'))

    def test_profiles(self):
        from model import attendance
        early=attendance([0,36,90,160,230,280,315],500)
        late=attendance([0,5,20,52,110,200,315],500)
        self.assertLess(early[0],late[0])
        for size in (1,50,500):
            for t in range(13):
                total,(lo,hi),curve=attendance([0]*t+[size//2],size)
                self.assertTrue(size//2<=lo<=total<=hi<=size)
                self.assertEqual(curve,sorted(curve))
                self.assertEqual(curve[-1],total)

    def test_cloud_routes(self):
        from unittest.mock import patch
        with patch.dict(app.os.environ,ACCESS_KEY='demo'):
            self.assertIn('Bhoj',app.handler(dict(rawPath='/'),None)['body'])
            self.assertEqual(app.handler(dict(rawPath='/api',headers={}),None)['statusCode'],403)
            with patch.object(app,'cloud',return_value={'ok':True}):
                self.assertEqual(app.handler(dict(rawPath='/api',headers={'x-bhoj-key':'demo'}),None)['statusCode'],200)
    def test_shared_stations(self):
        from planner import schedule,DEFAULTS,RECIPES
        dishes=app.forecast(app.start())['dishes']
        for stations in range(1,7):
            tasks=schedule(dishes,{**DEFAULTS,'stations':stations},90)
            free=[0]*stations
            totals=[0]*4
            for task in tasks:
                lane=task['station']-1
                i=task['dish']
                self.assertGreaterEqual(task['start'],free[lane])
                free[lane]=task['end']
                self.assertLessEqual(45-task['end'],RECIPES[i][2])
                self.assertLessEqual(task['qty'],RECIPES[i][0])
                totals[i]+=task['qty']
            self.assertEqual(totals,[d['need'] for d in dishes])
        self.assertFalse(any(t['late'] for t in tasks))

    def test_replan_and_winter(self):
        s=app.start()
        before=app.forecast(s)
        settings={**before['settings'],'delay':60,'fog':3,'temp':2}
        result=app.forecast(app.change(s,dict(op='settings',**settings)))
        self.assertNotEqual([d['baseline'] for d in result['dishes']],[d['baseline'] for d in before['dishes']])
        self.assertEqual(result['total'],before['total'])
        t=result['tasks'][0]
        app.change(s,dict(op='made',index=t['dish'],count=t['qty']))
        self.assertEqual(app.forecast(s)['dishes'][t['dish']]['need'],result['dishes'][t['dish']]['need']-t['qty'])
        with self.assertRaises(ValueError): app.change(s,dict(op='settings',**{**settings,'stations':0}))

    def test_prediction_report(self):
        import csv
        from inference import predict
        with (app.ROOT/'team/bhoj/reports/test_predictions.csv').open() as f:
            errors=[abs(predict(row)-float(row['predicted_servings'])) for row in csv.DictReader(f)]
        self.assertEqual(len(errors),2043)
        self.assertLess(max(errors),.001)
