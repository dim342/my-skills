"""sxtwl 兼容层（shim）

原排盘引擎依赖 sxtwl（C 扩展，Python 3.12 无预编译包）。
本模块用纯 Python 库 lunar-python 实现 qimen.py 用到的全部 sxtwl API，
行为对照 sxtwl 2.0.7 源码逐条核对：

- getYearGZ  -> 立春换年（lunar: getYearInGanZhiExact）
- getMonthGZ -> 节气换月（lunar: getMonthInGanZhiExact）
- getDayGZ   -> 当日日柱
- getHourGZ  -> step=(hour+1)//2; tg=((日干%5)*2+step)%10; dz=step%12
                （与 sxtwl getShiGz 默认 isZaoWanZiShi=true 一致：23点按次日子时）
- hasJieQi / getJieQi / getJieQiJD
  -> 节气索引 0=冬至（与 sxtwl 一致）；
     getJieQiJD 返回"以 UTC 解读即得北京时刻"的儒略日，
     与 qimen.py 中 jd->unix->UTC+8 的换算正好还原北京时间。
"""

from datetime import datetime

from lunar_python import Solar

TG = '甲乙丙丁戊己庚辛壬癸'
DZ = '子丑寅卯辰巳午未申酉戌亥'
JQ = ["冬至", "小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
      "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露",
      "秋分", "寒露", "霜降", "立冬", "小雪", "大雪"]


class GZ:
    __slots__ = ('tg', 'dz')

    def __init__(self, tg, dz):
        self.tg = tg
        self.dz = dz


def _parse_gz(s):
    return GZ(TG.index(s[0]), DZ.index(s[1]))


class _Day:
    def __init__(self, y, m, d):
        self.y, self.m, self.d = y, m, d
        self._lunar = Solar.fromYmd(y, m, d).getLunar()
        self._jq_name = None
        self._jq_solar = None
        self._find_jq()

    def _find_jq(self):
        name = self._lunar.getJieQi()  # 当天是节气则返回节气名，否则 ''
        if not name:
            return
        sd = self._lunar.getJieQiTable().get(name)
        if sd is None:
            for jq in (self._lunar.getPrevJieQi(False),
                       self._lunar.getNextJieQi(False)):
                if jq.getName() == name:
                    sd = jq.getSolar()
                    break
        self._jq_name = name
        self._jq_solar = sd

    def hasJieQi(self):
        return self._jq_name is not None

    def getJieQi(self):
        return JQ.index(self._jq_name)

    def getJieQiJD(self):
        sd = self._jq_solar
        bj = datetime(sd.getYear(), sd.getMonth(), sd.getDay(),
                      sd.getHour(), sd.getMinute(), sd.getSecond())
        utc_seconds = (bj - datetime(1970, 1, 1)).total_seconds() - 8 * 3600
        return 2440587.5 + utc_seconds / 86400.0

    def getYearGZ(self):
        return _parse_gz(self._lunar.getYearInGanZhiExact())

    def getMonthGZ(self):
        return _parse_gz(self._lunar.getMonthInGanZhiExact())

    def getDayGZ(self):
        return _parse_gz(self._lunar.getDayInGanZhi())

    def getHourGZ(self, hour):
        day_tg = self.getDayGZ().tg
        step = (hour + 1) // 2
        return GZ(((day_tg % 5) * 2 + step) % 10, step % 12)


def fromSolar(year, month, day):
    return _Day(year, month, day)
