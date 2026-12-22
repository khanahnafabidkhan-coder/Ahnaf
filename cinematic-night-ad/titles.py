"""Generate the ASS title track. Times are source-video seconds; OFFSET maps them onto the trimmed edit."""
import sys

OFFSET = 6.6
AMBER, WHITE = r"&H003BA3FF&", r"&H00FFFFFF&"

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kicker,Montserrat,24,&H003BA3FF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,7,0,1,0,2,5,0,0,0,1
Style: Head,Hind Siliguri,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,0,3,5,0,0,0,1
Style: Sub,Hind Siliguri Medium,30,&H00E6F0F2,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,0,2,5,0,0,0,1
Style: Bar,Hind Siliguri,10,&H003BA3FF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def ts(t):
    t = max(0.0, t - OFFSET)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"

def ev(start, end, style, text, layer=1):
    return f"Dialogue: {layer},{ts(start)},{ts(end)},{style},,0,0,0,,{text}"

def rise(x, y, delay=0, fade_out=250):
    """Fade, drift up and de-blur in; `delay` staggers lines within a card (ms)."""
    d = int(delay)
    return (rf"{{\an5\pos({x},{y})\alpha&HFF&\blur8\move({x},{y + 22},{x},{y},{d},{d + 450})"
            rf"\t({d},{d + 450},\alpha&H00&\blur0.6)\fad(0,{fade_out})}}")

def card(start, end, kicker=None, head=None, sub=None, y=250, head_size=60):
    out, yy = [], y
    if kicker:
        out.append(ev(start, end, "Kicker", rise(360, yy) + kicker))
        bar = rf"{{\an5\pos(360,{yy + 24})\p1\fscx0\t(80,520,\fscx100)\fad(150,250)}}m 0 0 l 56 0 l 56 3 l 0 3{{\p0}}"
        out.append(ev(start, end, "Bar", bar))
        yy += 72
    if head:
        out.append(ev(start, end, "Head", rise(360, yy, 120) + rf"{{\fs{head_size}}}" + head))
        yy += int(head_size * 1.05)
    if sub:
        out.append(ev(start, end, "Sub", rise(360, yy, 260) + sub))
    return out

def feature(start, end, n, text):
    return card(start, end, kicker=f"0{n}  /  06", head=text, head_size=56)

events = [
    *card(7.0, 14.5, "AI VIDEO COURSE", "AI দিয়ে প্রফেশনাল ভিডিও", "সিনেমাটিক  •  অ্যানিমেশন  •  মোশন গ্রাফিক্স"),
    *card(14.6, 17.5, head="আপনার জন্য দারুণ সুযোগ!"),
    *card(17.5, 21.7, "STEP ONE", "ভিডিও আইডিয়া ও স্ক্রিপ্ট"),
    *feature(21.7, 24.3, 1, "Google Flow দিয়ে সিনেমাটিক ভিডিও"),
    *feature(24.3, 27.6, 2, "কার্টুন অ্যানিমেশন"),
    *feature(27.6, 29.5, 3, "মোশন গ্রাফিক্স"),
    *feature(29.5, 32.0, 4, "প্রোডাক্ট ডিজাইন"),
    *feature(32.0, 35.6, 5, "প্রফেশনাল ভিডিও বিজ্ঞাপন"),
    *feature(35.6, 39.6, 6, "এডিটিং থেকে ফাইনাল ভিডিও"),
    # price reveal: punch-in scale on the amount
    ev(43.8, 47.7, "Kicker", rise(360, 210) + "COURSE FEE"),
    ev(43.8, 47.7, "Bar", r"{\an5\pos(360,234)\p1\fscx0\t(80,520,\fscx100)\fad(150,250)}m 0 0 l 56 0 l 56 3 l 0 3{\p0}"),
    ev(43.8, 47.7, "Sub", rise(360, 280, 80) + r"{\fs40}মাত্র"),
    ev(44.1, 47.7, "Head", r"{\an5\pos(360,365)\fs130\c" + AMBER + r"\fscx135\fscy135\alpha&HFF&\blur10"
       r"\t(0,260,\fscx100\fscy100\alpha&H00&\blur0.8)\fad(0,250)}৬৫০{\fs52\c&H00FFFFFF&} টাকা"),
    *card(47.7, 51.3, "START TODAY", "শুরু করুন আপনার\\NAI ক্রিয়েটিভ জার্নি", y=230),
    *card(51.3, 58.0, "WHO IS IT FOR", "ফ্রিল্যান্সার", "কনটেন্ট ক্রিয়েটর  •  নিজের ব্যবসা"),
    # end card
    *card(58.0, 62.4, "AI VIDEO COURSE", "এই কোর্সটি আপনার জন্য", y=230),
    ev(58.4, 62.4, "Head", r"{\an5\pos(360,1090)\p1\c" + AMBER + r"\alpha&HFF&\t(0,400,\alpha&H00&)\fad(0,300)}"
       r"m 38 0 l 302 0 b 323 0 340 17 340 38 b 340 59 323 76 302 76 l 38 76 b 17 76 0 59 0 38 b 0 17 17 0 38 0{\p0}", layer=1),
    ev(58.4, 62.4, "Head", r"{\an5\pos(360,1088)\fnNoto Sans Bengali\fs36\c&H00101418&\shad0\alpha&HFF&\t(0,400,\alpha&H00&)\fad(0,300)}এখনই ভর্তি হোন", layer=2),
]

open(sys.argv[1], "w").write(HEADER + "\n".join(events) + "\n")
