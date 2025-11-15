001: b = 3.14
002: a = 5
003: t1 = a + 2.5
004: b = t1
005: print a
006: t2 = a < 10
007: t3 = a + 1
008: a = t3
009: t4 = b + 1.0
010: b = t4
011: t5 = a < 12
012: t6 = a + 1
013: a = t6
014: label L1
015: ifFalse t5 goto L2
016: goto L1
017: label L2
