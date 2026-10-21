import unittest
from nutriscore2023 import points,calculate,grade,T

class Algorithm(unittest.TestCase):
 def test_thresholds(self):
  from decimal import Decimal
  for key, thresholds in T.items():
   for t in set(thresholds):
    x=Decimal(str(t))
    below=points(x-Decimal('.00001'),key)
    at=points(x,key); above=points(x+Decimal('.00001'),key)
    if key=='sat_ratio':self.assertGreater(at,below);self.assertEqual(at,above)
    else:self.assertEqual(at,below);self.assertGreater(above,at)
 def test_general_hand_cases(self):
  self.assertEqual(calculate(0,0,0,0,0,0,0)['score'],0)
  # N=4 energy + 2 sugar + 1 saturate + 1 salt =8; P=2 fiber+3 protein+1 FVL=6
  z=calculate(1500,7,2,.4,5,8,50)
  self.assertEqual((z['score'],z['grade']),(2,'b'))
  # High N excludes protein even when FVL gets 5 points (unlike old algorithm).
  z=calculate(1500,30,2,.4,5,20,81)
  self.assertFalse(z['protein_counted']);self.assertEqual(z['score'],7)
 def test_branches(self):
  base=[1500,30,2,.4,5,20,81]
  self.assertEqual(calculate(*base,branch='cheese')['score'],0)
  self.assertEqual(calculate(1500,7,2,.4,5,20,50,branch='red_meat')['protein_points_used'],2)
  self.assertEqual(calculate(3700,0,10,0,0,0,0,branch='fat_nuts_seeds',fat=100)['score'],4)
  self.assertEqual(calculate(0,0,0,0,0,0,0,branch='beverage',sweeteners=True)['score'],4)
 def test_grade_boundaries(self):
  self.assertEqual([grade(x) for x in [0,1,2,3,10,11,18,19]],list('abbccdde'))
  self.assertEqual(grade(-6,'fat_nuts_seeds'),'a');self.assertEqual(grade(-5,'fat_nuts_seeds'),'b')
 def test_missing_not_zero(self):
  with self.assertRaises(Exception):calculate(0,0,0,0,'',0,0)
  with self.assertRaises(ValueError):calculate(0,0,0,0,0,0,101)
  with self.assertRaises(Exception):calculate(0,0,0,0,0,None,0)
  self.assertFalse(calculate(4000,60,10,5,0,None,0)['protein_counted'])
if __name__=='__main__':unittest.main()
