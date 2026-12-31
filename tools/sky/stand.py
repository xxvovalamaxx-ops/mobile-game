"""Where sun and moon stand: the same sums as src/world/heavens.gd, to choose the day and to check them.

Meeus, Astronomical Algorithms, 2nd edition: sun chapter 25 (low accuracy), moon chapter 47 (the larger terms).
Run it for a table of October 2126.
"""
import math as m

S = lambda d: m.sin(m.radians(d))
C = lambda d: m.cos(m.radians(d))

# D, M, M', F, longitude (1e-6 degrees, sine), distance (metres, cosine)
LONG = [(0,0,1,0,6288774,-20905355),(2,0,-1,0,1274027,-3699111),(2,0,0,0,658314,-2955968),(0,0,2,0,213618,-569925),
 (0,1,0,0,-185116,48888),(0,0,0,2,-114332,-3149),(2,0,-2,0,58793,246158),(2,-1,-1,0,57066,-152138),(2,0,1,0,53322,-170733),
 (2,-1,0,0,45758,-204586),(0,1,-1,0,-40923,-129620),(1,0,0,0,-34720,108743),(0,1,1,0,-30383,104755),(2,0,0,-2,15327,10321),
 (0,0,1,2,-12528,0),(0,0,1,-2,10980,79661),(4,0,-1,0,10675,-34782),(0,0,3,0,10034,-23210)]
LAT = [(0,0,0,1,5128122),(0,0,1,1,280602),(0,0,1,-1,277693),(2,0,0,-1,173237),(2,0,-1,1,55413),(2,0,-1,-1,46271),
 (2,0,0,1,32573),(0,0,2,1,17198),(2,0,1,-1,9266),(0,0,2,-1,8822)]

def sun(T):
    """apparent longitude, distance in astronomical units"""
    L = 280.46646 + 36000.76983*T + 0.0003032*T*T
    M = 357.52911 + 35999.05029*T - 0.0001537*T*T
    c = (1.914602 - 0.004817*T)*S(M) + (0.019993 - 0.000101*T)*S(2*M) + 0.000289*S(3*M)
    e = 0.016708634 - 0.000042037*T
    node = 125.04 - 1934.136*T
    return (L + c - 0.00569 - 0.00478*S(node)) % 360, 1.000001018*(1 - e*e)/(1 + e*C(M + c))

def moon(T):
    """longitude, latitude, distance in km"""
    L = 218.3164477 + 481267.88123421*T - 0.0015786*T*T
    D = 297.8501921 + 445267.1114034*T - 0.0018819*T*T
    M = 357.5291092 + 35999.0502909*T - 0.0001536*T*T
    N = 134.9633964 + 477198.8675055*T + 0.0087414*T*T
    F = 93.2720950 + 483202.0175233*T - 0.0036539*T*T
    E = 1 - 0.002516*T
    lon = sum(a*(E if b else 1)*S(d*D + b*M + n*N + f*F) for d,b,n,f,a,_ in LONG)
    dist = sum(r*(E if b else 1)*C(d*D + b*M + n*N + f*F) for d,b,n,f,_,r in LONG)
    lat = sum(a*(E if b else 1)*S(d*D + b*M + n*N + f*F) for d,b,n,f,a in LAT)
    lat += -2235*S(L) + 382*S(119.75 + 131.849*T + F) 
    lon += 3958*S(119.75 + 131.849*T) + 1962*S(L - F)
    node = 125.04 - 1934.136*T
    return (L + lon*1e-6 - 0.00478*S(node)) % 360, lat*1e-6, 385000.56 + dist*1e-3

def tilt(T):
    return 23.4392911 - 0.0130042*T + 0.00256*C(125.04 - 1934.136*T)

def equator(lon, lat, eps):
    return (m.degrees(m.atan2(S(lon)*C(eps) - m.tan(m.radians(lat))*S(eps), C(lon))) % 360,
            m.degrees(m.asin(S(lat)*C(eps) + C(lat)*S(eps)*S(lon))))

def jd(y, mo, d):
    if mo <= 2: y -= 1; mo += 12
    a = y//100
    return int(365.25*(y + 4716)) + int(30.6001*(mo + 1)) + d + 2 - a + a//4 - 1524.5

LATITUDE, EAST = 48.5, 17.0

def stand(noon, hour, day=0):
    """noon: Julian day of true noon at the clinic. Returns (sun height, moon height, moon bearing, share lit, distance)"""
    T = (noon + day + (hour - 12)/24 - 2451545.0)/36525
    eps = tilt(T)
    ls, _ = sun(T); ra, dec = equator(ls, 0, eps)
    lm, bm, dist = moon(T); rm, dm = equator(lm, bm, eps)
    H = (hour - 12)*15
    def up(h, d): return S(LATITUDE)*S(d) + C(LATITUDE)*C(d)*C(h)
    hm = H + ra - rm
    elong = m.degrees(m.acos(C(bm)*C(lm - ls)))
    u = up(hm, dm)
    az = (m.degrees(m.atan2(C(dm)*S(hm), C(dm)*C(hm)*S(LATITUDE) - S(dm)*C(LATITUDE))) + 180) % 360
    alt = m.degrees(m.asin(u)) - m.degrees(m.asin(6378.14/dist))*m.sqrt(1 - u*u)
    return m.degrees(m.asin(up(H, dec))), alt, az, (1 - C(elong))/2, dist, elong, (lm - ls) % 360

def true_noon(y, mo, d):
    t = jd(y, mo, d) + 0.5 - EAST/360
    T = (t - 2451545)/36525
    ls, _ = sun(T); ra, _ = equator(ls, 0, tilt(T))
    mean = (280.46646 + 36000.76983*T - 0.0057183) % 360
    eot = ((mean - ra + 180) % 360 - 180)/360
    return t - eot

if __name__ == "__main__":
    T = (jd(1992, 4, 12) - 2451545)/36525
    l, b, r = moon(T); print("Meeus 47.a  want 133.167265 -3.229126 368409.7 / 134.688470 13.768368:", l, b, r, equator(l, b, tilt(T)))
    T = (jd(1992, 10, 13) - 2451545)/36525
    l, r = sun(T); print("Meeus 25.a  want 199.90895 0.99766 / 198.38083 -7.78507:", l, r, equator(l, 0, tilt(T)))
    print("day   rises  sets  highest  lit at 20h  distance")
    for d in range(5, 26):
        n = true_noon(2126, 10, d)
        hours = [12 + i/20 for i in range(481)]
        a = [stand(n, h)[1] for h in hours]
        rise = [hours[i] for i in range(1, 481) if a[i-1] < -0.3 <= a[i]]
        sets = [hours[i] for i in range(1, 481) if a[i-1] >= -0.3 > a[i]]
        s = stand(n, 20)
        print(d, "%.4f" % n, "rise", ["%.1f" % (h % 24) for h in rise], "set", ["%.1f" % (h % 24) for h in sets], "max %.0f" % max(a), "lit %.2f" % s[3], "waxing" if s[6] < 180 else "waning", "20h alt %.0f az %.0f" % (s[1], s[2]), "%.0f km" % s[4], "sun noon %.1f" % stand(n, 12)[0])
