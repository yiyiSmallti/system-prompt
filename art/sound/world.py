"""合成大世界的环境声和街上的小动静：全部用公式算出来，没有录音素材，也就没有授权问题。

环境声 10 段（32 kHz 立体声，首尾相接）→ Resources/Audio/Ambience/<名字>.wav
音效 10 个（48 kHz 单声道）            → Resources/Audio/SFX/<名字>.wav

用法：python world.py <game/Assets/SystemPrompt/Resources/Audio> [只做哪几个，逗号隔开]
需要 numpy、scipy。同一份脚本每次算出来的都一样。

环境声的无缝循环靠「一切都绕着圈算」：噪声直接在频谱上造（天然是周期的），起伏用周期函数，鸟叫、车声
超出结尾的部分接回开头，混响用循环卷积。
"""
import pathlib
import sys
import zlib

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt, sosfiltfilt

LOOP = 32000
SFX = 48000
TAU = 2 * np.pi


# ------------------------------------------------------------------ 循环用的积木

class Bed:
    """一段首尾相接的立体声。"""

    def __init__(self, name, seconds):
        self.rng = np.random.default_rng(zlib.crc32(name.encode()))
        self.n = int(seconds * LOOP)
        self.sec = seconds
        self.t = np.arange(self.n) / LOOP
        self.out = np.zeros((2, self.n))

    # 频谱形状 shape(f) 的噪声，均方根是 1。左右声道 wide 成不相干。
    def noise(self, shape, wide=1.0):
        f = np.fft.rfftfreq(self.n, 1 / LOOP)
        mag = shape(np.maximum(f, 1.0)) * (f > 18)
        a, b = (np.fft.irfft(mag * np.exp(1j * self.rng.uniform(0, TAU, len(f))), self.n) for _ in range(2))
        left, right = a, a * (1 - wide) + b * wide
        return np.stack([left / rms(left), right / rms(right)])

    # 慢慢起伏的一条线，0…1 之间，最快每秒 rate 个来回。
    def drift(self, rate, low=0.0):
        f = np.fft.rfftfreq(self.n, 1 / LOOP)
        k = np.where((f > 0) & (f <= rate), 1 / np.sqrt(np.maximum(f, 1e-9)), 0)
        x = np.fft.irfft(k * np.exp(1j * self.rng.uniform(0, TAU, len(f))), self.n)
        x = (x - x.min()) / (x.max() - x.min())
        return low + (1 - low) * x

    def add(self, x, gain):
        self.out += x * gain

    # 单声道的一小段放到 at 秒，pan −1 左 … 1 右；超出结尾的接回开头。
    def put(self, x, at, gain, pan=0.0, into=None):
        out = self.out if into is None else into
        i = (np.arange(len(x)) + int(at * LOOP)) % self.n
        angle = (pan + 1) * np.pi / 4
        np.add.at(out[0], i, x * gain * np.cos(angle))
        np.add.at(out[1], i, x * gain * np.sin(angle))

    def layer(self):
        return np.zeros((2, self.n))

    # 远处的声音：高音被空气吃掉，再加上回声。
    def far(self, x, seconds, wet, top):
        n = min(self.n, int(seconds * 1.6 * LOOP))
        t = np.arange(n) / LOOP
        out = []
        for c in x:
            tail = self.rng.standard_normal(n) * np.exp(-6.9 * t / seconds)
            tail = sosfilt(butter(1, top * 0.7, fs=LOOP, output="sos"), tail)
            tail[: int(0.012 * LOOP)] = 0
            ir = np.zeros(self.n)
            ir[:n] = tail / np.sqrt(np.sum(tail ** 2)) * wet
            ir[0] += 1 - wet
            spec = np.fft.rfft(c) * np.fft.rfft(ir)
            f = np.fft.rfftfreq(self.n, 1 / LOOP)
            out.append(np.fft.irfft(spec / np.sqrt(1 + (f / top) ** 4), self.n))
        return np.stack(out)


def rms(x):
    return np.sqrt(np.mean(x ** 2)) + 1e-12


def top(x):
    return np.abs(x).max()


# 从 low 到 high 的一段频带，按每八度 slope 分贝往下斜，两头各 skirt 个八度过渡。
def band(low, high, slope=-3.0, skirt=0.8):
    def shape(f):
        o = np.log2(f / low)
        edge = 1 / (1 + np.exp(-6 * o / skirt)) / (1 + np.exp(6 * np.log2(f / high) / skirt))
        return edge * 10 ** (slope * o / 20)
    return shape


def smooth(x, lo, hi):
    k = np.clip((x - lo) / (hi - lo), 0, 1)
    return k * k * (3 - 2 * k)


# 一条音高线上的纯音，partials 是各倍频的响度。
def tone(freq, rate, partials=(1.0,)):
    phase = TAU * np.cumsum(freq) / rate
    return sum(a * np.sin(phase * (i + 1)) for i, a in enumerate(partials))


def line(points, n):
    x, y = zip(*points)
    return np.interp(np.arange(n) / max(n - 1, 1), x, y)


def hump(n, attack, release, rate):
    t = np.arange(n) / rate
    return smooth(t, 0, attack) * smooth(n / rate - t, 0, release)


# ------------------------------------------------------------------ 鸟

def sparrow(rng):
    """麻雀：啾、啾啾，每声往下滑再挑一下。"""
    parts = []
    for _ in range(rng.integers(2, 6)):
        n = int(rng.uniform(0.05, 0.085) * LOOP)
        top = rng.uniform(5000, 6100)
        f = line([(0, top * 0.82), (0.18, top), (0.72, top * 0.62), (1, top * 0.72)], n)
        parts += [tone(f, LOOP, (1, 0.12)) * hump(n, 0.006, 0.03, LOOP) * rng.uniform(0.6, 1), np.zeros(int(rng.uniform(0.07, 0.17) * LOOP))]
    return np.concatenate(parts)


def bulbul(rng):
    """栗耳短脚鹎：城里最常听见的「咿——哟」。"""
    parts = []
    for _ in range(rng.integers(2, 4)):
        n = int(rng.uniform(0.2, 0.28) * LOOP)
        f = line([(0, 2700), (0.25, 3500), (0.55, 3250), (1, 2350)], n) * rng.uniform(0.97, 1.03)
        parts += [tone(f, LOOP, (1, 0.3, 0.1)) * hump(n, 0.02, 0.09, LOOP), np.zeros(int(rng.uniform(0.1, 0.22) * LOOP))]
    return np.concatenate(parts)


def warbler(rng):
    """树莺：春天的「呼——呵唧哟」。先是一条平的哨音越来越响，再急急地翻三下。"""
    k = rng.uniform(0.96, 1.04)
    n = int(0.95 * LOOP)
    long = tone(np.full(n, 1650 * k), LOOP, (1, 0.03)) * line([(0, 0), (0.25, 0.25), (0.9, 0.85), (1, 0)], n)
    m = int(0.42 * LOOP)
    f = k * line([(0, 2100), (0.13, 3300), (0.27, 2500), (0.4, 4300), (0.52, 3500), (0.62, 4500), (1, 2300)], m)
    a = line([(0, 0), (0.05, 1), (0.25, 0.7), (0.3, 0.15), (0.36, 1), (0.52, 0.75), (0.56, 0.2), (0.62, 1), (0.85, 0.6), (1, 0)], m)
    return np.concatenate([long, np.zeros(int(0.03 * LOOP)), tone(f, LOOP, (1, 0.08)) * a])


def dove(rng):
    """山斑鸠：住宅区清早的「嘚——嘚、咕、咕」。"""
    parts = []
    for _ in range(2):
        for seconds, f0, loud in ((0.42, 505, 0.8), (0.36, 520, 1), (0.2, 455, 0.8), (0.24, 450, 0.7)):
            n = int(seconds * LOOP)
            f = f0 * (1 + 0.03 * np.sin(np.pi * np.arange(n) / n))
            rough = 1 + 0.25 * np.sin(TAU * 24 * np.arange(n) / LOOP) * (f0 > 480)
            parts += [tone(f, LOOP, (1, 0.18, 0.05)) * rough * loud * hump(n, 0.05, 0.1, LOOP), np.zeros(int(0.12 * LOOP))]
        parts.append(np.zeros(int(0.18 * LOOP)))
    return np.concatenate(parts)


def flock(b, plan):
    layer = b.layer()
    for kind, count, gain in plan:
        for i in range(count):
            at = (i + b.rng.uniform(0.1, 0.9)) / count * b.sec
            b.put(kind(b.rng), at, gain * b.rng.uniform(0.45, 1), b.rng.uniform(-0.9, 0.9), layer)
    b.out += b.far(layer, 1.2, 0.45, 9000)


# ------------------------------------------------------------------ 风、水、车、人声

def wind(b, gain, low, high, rate=0.3, calm=0.25, slope=-3.0):
    for part in range(3):
        a = low * (high / low) ** (part / 3)
        c = low * (high / low) ** ((part + 1) / 3)
        gust = np.stack([b.drift(rate, calm), b.drift(rate, calm)]) ** 1.6
        b.add(b.noise(band(a, c, slope)) * (0.55 * gust + 0.45 * gust.mean(0)), gain * 10 ** (slope * part / 20))


def water(b, flow, drops, rate, low=420, high=2600, pan=0.9):
    for lo, hi, k, beat in ((250, 700, 1.0, 2.5), (700, 1800, 0.7, 6), (1800, 5200, 0.3, 10)):
        b.add(b.noise(band(lo, hi, -2)) * np.stack([b.drift(beat, 0.1), b.drift(beat, 0.1)]) ** 1.5, flow * k)
    layer = b.layer()
    # 水泡：一声短短的、往上挑的「咚」。
    for _ in range(int(rate * b.sec)):
        f = low * (high / low) ** b.rng.uniform()
        n = int(np.clip(b.rng.uniform(26, 60) / f, 0.012, 0.11) * LOOP)
        t = np.arange(n) / n
        x = np.sin(TAU * np.cumsum(f * (1 + 0.22 * t)) / LOOP) * np.exp(-5.5 * t) * smooth(t, 0, 0.04)
        b.put(x, b.rng.uniform(0, b.sec), drops * min(b.rng.lognormal(-0.6, 0.9), 1.8), b.rng.uniform(-pan, pan), layer)
    b.out += b.far(layer, 0.35, 0.3, 7000)


def cars(b, passes, gain):
    layer = b.layer()
    for i in range(passes):
        n = int(b.rng.uniform(5.5, 7.5) * LOOP)
        t = np.linspace(-1, 1, n)
        near = 1 / (1 + (t / 0.2) ** 2)
        hiss = b.rng.standard_normal(n)
        tyre = sosfilt(butter(2, (420, 1500), "band", fs=LOOP, output="sos"), hiss)
        body = sosfilt(butter(2, (60, 260), "band", fs=LOOP, output="sos"), hiss)
        f = b.rng.uniform(62, 88) * (1 - 0.05 * np.tanh(t / 0.15))
        hum = tone(f, LOOP, (0.6, 1, 0.5, 0.4, 0.2, 0.15))
        x = tyre / rms(tyre) * near + body / rms(body) * near ** 0.7 * 0.9 + hum / rms(hum) * near ** 0.8 * 0.35
        x *= hump(n, 1.2, 1.2, LOOP)
        way = b.rng.choice((-1, 1))
        at = (i + b.rng.uniform(0.1, 0.8)) / passes * b.sec
        left, right = b.layer(), b.layer()
        side = 0.5 + 0.42 * way * np.tanh(t / 0.35)
        loud = b.rng.uniform(0.55, 1)
        b.put(x * np.cos(side * np.pi / 2), at, gain * loud, -1, left)
        b.put(x * np.sin(side * np.pi / 2), at, gain * loud, 1, right)
        layer += left + right
    b.out += b.far(layer, 0.9, 0.35, 2600)


VOWELS = {"a": (800, 1250, 2700), "i": (300, 2300, 3000), "u": (340, 1150, 2300), "e": (480, 1950, 2600), "o": (460, 850, 2600)}


def babble(b, people, gain, room, top):
    """一片听不清说什么的人声：每个人按音节换口型，再丢进大厅的回声里。"""
    layer = b.layer()
    for _ in range(people):
        pitch = b.rng.choice((b.rng.uniform(105, 145), b.rng.uniform(190, 260)))
        at, where, loud = b.rng.uniform(0, b.sec), b.rng.uniform(-0.8, 0.8), b.rng.uniform(0.4, 1)
        stop = at + b.sec * 0.8
        while at < stop:
            words = b.rng.integers(4, 13)
            fall = pitch * b.rng.uniform(0.95, 1.3)
            for w in range(words):
                if b.rng.uniform() < 0.45:                            # 字头的「s、k、t」
                    n = int(b.rng.uniform(0.02, 0.07) * LOOP)
                    puff = sosfilt(butter(2, (1700, 5200), "band", fs=LOOP, output="sos"), b.rng.standard_normal(n))
                    b.put(puff / rms(puff) * hump(n, 0.004, 0.02, LOOP), at, loud * 0.35, where, layer)
                    at += n / LOOP * 0.8
                n = int(b.rng.uniform(0.11, 0.2) * LOOP)
                lift = fall * b.rng.choice((1.0, 1.0, 1.16, 0.9))
                f = np.linspace(lift, lift * b.rng.uniform(0.86, 1.08), n)
                fall *= 0.975
                shape = VOWELS[b.rng.choice(list("aiueo"))]
                phase = TAU * np.cumsum(f) / LOOP
                x = np.zeros(n)
                for h in range(1, int(3200 / pitch)):
                    hz = h * f.mean()
                    k = sum(g / (1 + ((hz - c) / (60 + 0.07 * c)) ** 2) for c, g in zip(shape, (1, 0.5, 0.22)))
                    x += k / h ** 0.35 * np.sin(phase * h + h)
                b.put(x * hump(n, 0.03, 0.05, LOOP), at, loud, where, layer)
                at += n / LOOP * b.rng.uniform(0.85, 1.1)
            at += b.rng.uniform(0.4, 2.2)
    layer /= rms(layer)
    b.out += b.far(layer, room, 0.55, top) * gain


# ------------------------------------------------------------------ 环境声
# 风、水、车流这些整天都有的是打底的七段；鸟叫、音乐室的练习、车站的人声只在有它们的钟点叠上去（WorldSound 里管）。

def street():
    b = Bed("street", 28)
    b.add(b.noise(band(70, 280, -4)) * b.drift(0.25, 0.4), 0.3)
    b.add(b.noise(band(280, 1900, -5)) * b.drift(0.35, 0.3), 0.13)
    cars(b, 4, 0.5)
    return b, rms, -25


def park():
    b = Bed("park", 20)
    b.add(b.noise(band(80, 260, -5)), 0.05)
    wind(b, 0.14, 260, 1700, 0.22, 0.1, -3)
    wind(b, 0.12, 1700, 8500, 0.35, 0.02, -2)
    return b, rms, -30


def river():
    b = Bed("river", 18)
    b.add(b.noise(band(80, 260, -4)), 0.06)
    water(b, 0.2, 0.42, 130)
    wind(b, 0.05, 400, 2500, 0.25, 0.1)
    return b, rms, -27


def shrine():
    b = Bed("shrine", 24)
    b.add(b.noise(band(70, 220, -5)), 0.04)
    wind(b, 0.2, 180, 1500, 0.16, 0.05, -4)
    wind(b, 0.05, 1500, 6500, 0.28, 0.02, -3)
    water(b, 0.012, 0.16, 14, 800, 3200, 0.35)                # 手水舍的细流
    return b, rms, -30


def school():
    b = Bed("school", 20)
    b.add(b.noise(band(80, 260, -5)), 0.06)
    wind(b, 0.1, 300, 1700, 0.22, 0.1, -3)
    wind(b, 0.05, 1700, 8000, 0.35, 0.02, -2)
    return b, rms, -31


def station():
    b = Bed("station", 18)
    b.add(b.noise(band(70, 340, -4)) * b.drift(0.2, 0.6), 0.2)
    b.add(b.noise(band(340, 3000, -5)) * b.drift(0.3, 0.5), 0.08)
    b.add(np.stack([tone(np.full(b.n, 100.0), LOOP, (1, 0.5, 0.15))] * 2), 0.015)
    return b, rms, -30


def indoor():
    b = Bed("indoor", 14)
    b.add(b.noise(band(70, 420, -5), 0.6) * b.drift(0.2, 0.85), 1)
    b.add(b.noise(band(420, 2200, -6), 0.8), 0.13)
    b.add(np.stack([tone(np.full(b.n, 100.0), LOOP, (0.6, 1, 0.1, 0.25))] * 2), 0.05)
    return b, rms, -36


def birds():
    b = Bed("birds", 32)
    flock(b, ((sparrow, 9, 1), (bulbul, 2, 0.6), (dove, 1, 0.45), (warbler, 1, 0.9)))
    return b, top, -14


def practice():
    """学校的白天：音乐室那边吹奏乐部在练长音，操场上两声金属球棒、一声哨子。"""
    b = Bed("practice", 32)
    far = b.layer()
    at = 3.0
    for note in (233.08, 261.63, 293.66, 311.13, 349.23, 311.13, 293.66, 261.63):
        n = int(1.9 * LOOP)
        t = np.arange(n) / LOOP
        for k in range(5):
            wave = 1 + 0.004 * np.sin(TAU * b.rng.uniform(4.6, 5.6) * t + k) * smooth(t, 0.5, 1.1)
            x = tone(note * (0.5 if k == 0 else 1) * b.rng.uniform(0.994, 1.006) * wave, LOOP, (1, 0.8, 0.6, 0.35, 0.2, 0.1))
            b.put(x * hump(n, b.rng.uniform(0.06, 0.14), 0.35, LOOP), at + b.rng.uniform(0, 0.05), 0.09, -0.5, far)
        at += 1.72
    for when, loud in ((21.8, 1.0), (27.6, 0.65)):
        n = int(0.7 * LOOP)
        t = np.arange(n) / LOOP
        x = sum(g * np.sin(TAU * f * t) * np.exp(-t * d) for f, g, d in ((2210, 1, 7), (4870, 0.5, 11), (7630, 0.22, 16), (610, 0.5, 40)))
        b.put(x, when, loud, 0.6, far)
    n = int(0.55 * LOOP)
    trill = 2650 * (1 + 0.035 * np.sign(np.sin(TAU * 32 * np.arange(n) / LOOP)))
    b.put(tone(trill, LOOP, (1, 0.15)) * hump(n, 0.03, 0.12, LOOP), 24.9, 0.5, 0.35, far)
    b.out += b.far(far, 1.5, 0.6, 2600)
    flock(b, ((sparrow, 5, 0.8),))
    return b, top, -17


def crowd():
    """车站里的人：说话声、鞋跟、检票口的提示音。"""
    b = Bed("crowd", 28)
    babble(b, 16, 0.24, 1.5, 3000)
    hall = b.layer()
    for _ in range(8):
        at, pace, pan = b.rng.uniform(0, b.sec), b.rng.uniform(0.44, 0.56), b.rng.uniform(-0.8, 0.8)
        steps = b.rng.integers(9, 20)
        for s in range(steps):
            n = int(0.05 * LOOP)
            t = np.arange(n) / LOOP
            x = b.rng.standard_normal(n) * np.exp(-t * 110) + np.sin(TAU * b.rng.uniform(170, 230) * t) * np.exp(-t * 70)
            loud = np.sin(np.pi * (s + 0.5) / steps)
            b.put(x, at + s * pace + b.rng.uniform(-0.01, 0.01), 0.3 * loud, np.clip(pan + 0.5 * (s / steps - 0.5), -1, 1), hall)
    for when in (6.0, 20.0):                                  # 叮——咚——
        for f, late in ((987.77, 0), (783.99, 0.62)):
            n = int(1.6 * LOOP)
            t = np.arange(n) / LOOP
            b.put(tone(np.full(n, f), LOOP, (1, 0.12, 0.05)) * np.exp(-t * 3.2) * smooth(t, 0, 0.008), when + late, 0.26, -0.35, hall)
    b.out += b.far(hall, 1.9, 0.6, 4200)
    return b, rms, -27


# ------------------------------------------------------------------ 八个音效

class Shot:
    def __init__(self, name, seconds):
        self.rng = np.random.default_rng(zlib.crc32(name.encode()))
        self.n = int(seconds * SFX)
        self.t = np.arange(self.n) / SFX
        self.out = np.zeros(self.n)

    def hiss(self, low, high, n=None, order=2):
        x = self.rng.standard_normal(n or self.n)
        x = sosfilt(butter(order, (low, high), "band", fs=SFX, output="sos"), x)
        return x / rms(x)

    def put(self, x, at, gain=1.0):
        i = int(at * SFX)
        m = min(len(x), self.n - i)
        self.out[i:i + m] += x[:m] * gain

    # 外面空地上的一点回声。
    def air(self, seconds, wet, top=3500):
        n = int(seconds * 1.4 * SFX)
        t = np.arange(n) / SFX
        ir = self.rng.standard_normal(n) * np.exp(-6.9 * t / seconds)
        ir = sosfilt(butter(2, top, fs=SFX, output="sos"), ir)
        ir[: int(0.02 * SFX)] = 0
        size = self.n + n
        tail = np.fft.irfft(np.fft.rfft(self.out, size) * np.fft.rfft(ir / np.sqrt(np.sum(ir ** 2)), size), size)[: self.n]
        self.out += tail * wet

    # 喉咙里出来的声音：音高线 pitch、口型线 formants（每条是 (频率线, 响度)），grit 是沙哑。
    def throat(self, pitch, formants, tilt=0.9, grit=0.0, breath=0.0):
        n = len(pitch)
        if grit:
            shake = sosfiltfilt(butter(2, 95, fs=SFX, output="sos"), self.rng.standard_normal(n))
            pitch = pitch * (1 + grit * 0.05 * shake / rms(shake))
        phase = TAU * np.cumsum(pitch) / SFX
        x = np.zeros(n)
        for h in range(1, int(9000 / pitch.min()) + 1):
            hz = pitch * h
            k = sum(g / (1 + ((hz - f) / (70 + 0.09 * f)) ** 2) for f, g in formants)
            x += np.where(hz < 10000, k, 0) / h ** tilt * np.sin(phase * h + self.rng.uniform(0, 0.6))
        x /= rms(x)
        if grit:
            rough = sosfiltfilt(butter(2, (45, 160), "band", fs=SFX, output="sos"), self.rng.standard_normal(n))
            x *= 1 + grit * 0.45 * np.clip(rough / rms(rough), -2, 2)
        if breath:
            f = formants[1][0]
            x += self.hiss(float(np.mean(f)) * 0.6, float(np.mean(f)) * 2.2, n) * breath
        return x


def horn():
    s = Shot("horn", 0.95)
    for at, seconds in ((0.0, 0.13), (0.24, 0.3)):                # 按两下
        n = int(seconds * SFX)
        x = sum(tone(np.full(n, f), SFX, (0.7, 1, 0.8, 0.62, 0.5, 0.35, 0.25, 0.15)) for f in (418.0, 523.0))
        s.put(x * hump(n, 0.012, 0.045, SFX), at)
    s.out = sosfilt(butter(1, 2600, fs=SFX, output="sos"), s.out)
    s.air(0.55, 0.3)
    return s, 0.7


def doors():
    s = Shot("doors", 1.5)
    t = s.t
    s.out += s.hiss(1800, 9000) * smooth(t, 0, 0.012) * np.exp(-t * 9) * 0.55                 # 放气
    s.out += s.hiss(180, 1100) * smooth(t, 0.1, 0.45) * smooth(1.15 - t, 0, 0.35) * 0.4       # 门扇滑过去
    s.out += np.sin(TAU * 11.5 * t) ** 8 * s.hiss(900, 2600) * smooth(t, 0.15, 0.4) * smooth(1.1 - t, 0, 0.2) * 0.16
    n = int(0.3 * SFX)
    u = np.arange(n) / SFX
    s.put(np.sin(TAU * 92 * u * (1 - 0.6 * u)) * np.exp(-u * 26) * 1.5 + s.hiss(250, 1500, n) * np.exp(-u * 55) * 0.6, 1.12)
    s.air(0.35, 0.2)
    return s, 0.6


def wings():
    s = Shot("wings", 1.6)
    for bird in range(4):
        at, rate, loud = s.rng.uniform(0, 0.16), s.rng.uniform(8.6, 10.5), s.rng.uniform(0.55, 1)
        for flap in range(14):
            n = int(0.075 * SFX)
            u = np.arange(n) / n
            body = s.hiss(350, 1500, n) * np.sin(np.pi * u) ** 2 * 0.8 + s.hiss(1500, 6500, n) * np.exp(-((u - 0.45) / 0.13) ** 2) * 0.7
            away = np.exp(-flap * 0.2)
            s.put(body, at, loud * away)
            at += 1 / (rate * (1 + 0.02 * flap)) * s.rng.uniform(0.94, 1.06)
            if at > 1.5:
                break
    s.out *= smooth(1.6 - s.t, 0, 0.3)
    s.air(0.4, 0.18)
    return s, 0.55


def train():
    s = Shot("train", 7.0)
    t = s.t
    near = smooth(t, 0, 2.4) * smooth(7.0 - t, 0, 2.6)
    s.out += s.hiss(38, 130) * near * 1.0 + s.hiss(130, 520) * near ** 1.3 * 0.55 + s.hiss(600, 2600) * near ** 2 * 0.2
    whine = tone(line([(0, 420), (0.5, 640), (1, 560)], s.n), SFX, (1, 0.4, 0.15))
    s.out += whine * near ** 2 * 0.05
    at = 0.35                                                                                # 过钢轨接缝：哒哒、哒哒
    while at < 6.4:
        for late in (0.0, 0.135):
            n = int(0.16 * SFX)
            u = np.arange(n) / SFX
            hit = np.sin(TAU * 74 * u) * np.exp(-u * 24) * 1.6 + s.hiss(300, 1900, n) * np.exp(-u * 48) * 0.75
            s.put(hit, at + late, near[int(at * SFX)] * (1.15 if late else 0.9))
        at += 0.74
    s.air(0.9, 0.25, 1800)
    return s, 0.7


def purr():
    s = Shot("purr", 2.6)
    for start, seconds, rate, loud, top in ((0.05, 1.05, 25, 1.0, 420), (1.2, 0.5, 28, 0.55, 700), (1.72, 0.84, 25, 0.95, 420)):
        at = start
        while at < start + seconds:
            n = int(0.06 * SFX)
            u = np.arange(n) / SFX
            k = np.sin(np.pi * np.clip((at - start) / seconds, 0.03, 0.97)) ** 0.6
            pulse = (np.sin(TAU * 118 * u) + 0.7 * np.sin(TAU * 236 * u + 1) + 0.35 * np.sin(TAU * top * u)) * np.exp(-u * 85)
            s.put(pulse + s.hiss(200, 1100, n) * np.exp(-u * 120) * 0.35, at, loud * k * s.rng.uniform(0.85, 1.1))
            at += 1 / rate * s.rng.uniform(0.95, 1.05)
    return s, 0.5


def meow():
    s = Shot("meow", 1.05)
    n = int(0.78 * SFX)
    pitch = line([(0, 520), (0.14, 640), (0.36, 720), (0.62, 650), (1, 430)], n)
    f1 = line([(0, 330), (0.12, 420), (0.34, 980), (0.62, 860), (1, 430)], n)
    f2 = line([(0, 2300), (0.14, 2350), (0.36, 1800), (0.66, 1350), (1, 900)], n)
    loud = line([(0, 0), (0.05, 0.22), (0.13, 0.35), (0.3, 1), (0.6, 0.85), (0.85, 0.35), (1, 0)], n)
    s.put(s.throat(pitch, ((f1, 1), (f2, 0.8), (3500, 0.35)), 0.6, 0.12, 0.05) * loud, 0.02)
    s.air(0.3, 0.14)
    return s, 0.55


def caw():
    s = Shot("caw", 1.7)
    for at, loud in ((0.02, 1.0), (0.72, 0.85)):
        n = int(0.46 * SFX)
        pitch = line([(0, 430), (0.12, 520), (0.55, 500), (1, 400)], n)
        f1 = line([(0, 900), (0.15, 1350), (0.7, 1250), (1, 950)], n)
        s.put(s.throat(pitch, ((f1, 1), (f1 * 1.85, 0.6), (3900, 0.18)), 0.35, 0.75, 0.16) * hump(n, 0.035, 0.13, SFX), at, loud)
    s.air(0.9, 0.3, 2600)
    return s, 0.6


def bark():
    s = Shot("bark", 0.95)
    for at, loud in ((0.01, 1.0), (0.36, 0.85)):
        n = int(0.17 * SFX)
        pitch = line([(0, 420), (0.22, 760), (0.5, 640), (1, 330)], n)
        f1 = line([(0, 500), (0.25, 1050), (0.6, 900), (1, 500)], n)
        s.put(s.throat(pitch, ((f1, 1), (f1 * 1.8, 0.7), (3300, 0.3)), 0.5, 0.55, 0.3) * line([(0, 0), (0.06, 0.7), (0.2, 1), (0.55, 0.6), (1, 0)], n), at, loud)
    s.air(0.35, 0.2)
    return s, 0.65


# 学校的铃：走廊喇叭里放的四声一句的钟，两句。钟的泛音不成整数倍，高的先没。
def bell():
    s = Shot("bell", 7.2)
    for i, hz in enumerate((440.0, 349.2, 392.0, 261.6, 261.6, 392.0, 440.0, 349.2)):
        at = 0.02 + i * 0.66 + (0.34 if i > 3 else 0)
        n = int(min(2.6, 7.2 - at) * SFX)
        u = np.arange(n) / SFX
        x = sum(g * np.sin(TAU * hz * k * u + p) * np.exp(-u * d) for k, g, d, p in
                ((0.5, 0.22, 1.1, 0.3), (1, 1.0, 1.5, 0), (2.003, 0.55, 2.3, 0.7), (3.01, 0.34, 3.4, 1.9), (4.17, 0.20, 5.2, 0.4), (5.43, 0.12, 7.5, 2.2), (6.8, 0.06, 11, 1.1)))
        s.put(x * smooth(u, 0, 0.004) + s.hiss(1500, 5000, n) * np.exp(-u * 160) * 0.05, at)
    s.out = sosfilt(butter(1, (240, 5200), "band", fs=SFX, output="sos"), s.out)             # 喇叭
    s.air(1.1, 0.42, 3000)
    s.out *= smooth(7.2 - s.t, 0, 0.9)
    return s, 0.5


# 粉笔头在讲台上敲三下，时刻和动作 TapChalk 对着。
def chalk_tap():
    s = Shot("chalk_tap", 1.35)
    for at, loud in ((0.52, 0.8), (0.76, 0.85), (1.00, 1.0)):
        n = int(0.12 * SFX)
        u = np.arange(n) / SFX
        wood = sum(g * np.sin(TAU * f * u) * np.exp(-u * d) for f, g, d in ((310, 0.8, 60), (720, 1.0, 85), (1650, 0.6, 130)))
        s.put(wood + s.hiss(2500, 9000, n) * np.exp(-u * 420) * 1.1, at, loud)
    s.air(0.4, 0.16)
    return s, 0.5


# 指节敲一下柜台、桌面，比粉笔闷。一个文件一声，动作里每落一下放一次。
def knock():
    s = Shot("knock", 0.5)
    n = int(0.2 * SFX)
    u = np.arange(n) / SFX
    wood = sum(g * np.sin(TAU * f * u) * np.exp(-u * d) for f, g, d in ((165, 1.0, 34), (330, 0.7, 52), (610, 0.35, 90), (1240, 0.12, 160)))
    s.put(wood + s.hiss(900, 4200, n) * np.exp(-u * 600) * 0.5, 0.0, 1.0)
    s.air(0.3, 0.14)
    return s, 0.5


BEDS = (street, park, river, shrine, school, station, indoor, birds, practice, crowd)
SHOTS = (horn, doors, wings, train, purr, meow, caw, bark, bell, chalk_tap, knock)


# ------------------------------------------------------------------ 写文件

def write(path, rate, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1)
    dither = (rng.uniform(size=x.shape) - rng.uniform(size=x.shape)) / 32768
    wavfile.write(path, rate, np.round(np.clip(x + dither, -1, 1) * 32767).astype(np.int16))


def main(out, only):
    for make in BEDS:
        if only and make.__name__ not in only:
            continue
        bed, loud, level = make()
        x = bed.out / loud(bed.out) * 10 ** (level / 20)
        peak = np.abs(x).max()
        if peak > 0.7:                                      # 个别尖峰压圆，不动整体响度
            x = np.where(np.abs(x) > 0.5, np.sign(x) * (0.5 + 0.2 * np.tanh((np.abs(x) - 0.5) / 0.2)), x)
        write(out / "Ambience" / f"{make.__name__}.wav", LOOP, x.T)
        seam = np.abs(x[:, 0] - x[:, -1]).max() / np.abs(np.diff(x, axis=1)).max()
        print(f"{make.__name__:8} {bed.sec} s  响度 {20 * np.log10(rms(x)):.1f} dB  峰值 {20 * np.log10(np.abs(x).max()):.1f} dB  接头 {seam:.2f}")
    for make in SHOTS:
        if only and make.__name__ not in only:
            continue
        shot, peak = make()
        x = sosfiltfilt(butter(2, 30, "high", fs=SFX, output="sos"), shot.out)
        x *= smooth(np.arange(len(x)) / SFX, 0, 0.002) * smooth((len(x) - 1 - np.arange(len(x))) / SFX, 0, 0.02)
        x *= peak / np.abs(x).max()
        write(out / "SFX" / f"{make.__name__}.wav", SFX, x)
        print(f"{make.__name__:8} {len(x) / SFX:.2f} s  响度 {20 * np.log10(rms(x)):.1f} dB  峰值 {20 * np.log10(np.abs(x).max()):.1f} dB")


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), set(sys.argv[2].split(",")) if len(sys.argv) > 2 else set())
