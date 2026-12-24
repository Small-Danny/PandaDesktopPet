"""Apink release index. Keep editions, instrumentals and reissues in track order.

Dates follow the release market. See docs/reviews/COMPANION_CONTENT_20261219.md
for discrepancies between label pages and the Japanese fan club's catalogue.
"""
from typing import NamedTuple


class MemberCredits(NamedTuple):
    """Documented member participation only. Empty means no annotation."""
    lyricists: tuple[str, ...] = ()
    composers: tuple[str, ...] = ()


class Release(NamedTuple):
    date: str
    credit: str
    title: str
    tracks: tuple[str, ...]
    sources: tuple[str, ...]
    story_key: str = ""  # Override the date when two works share a release day.
    members: tuple[str, ...] = ()  # Singers on an OST or collaboration, for member filters.

    @property
    def is_apink_album(self) -> bool:
        """Group releases, including singles, special editions and compilations."""
        return self.credit in ("KR", "JP")

    @property
    def track_credits(self) -> tuple[MemberCredits, ...]:
        """Parallel to tracks. Story keys distinguish same-day releases."""
        credits = _WRITING.get(self.story_key or self.date, {})
        return tuple(credits.get(track, MemberCredits()) for track in self.tracks)

    @property
    def member_credits(self) -> MemberCredits:
        """Album summary in track order, deduplicated separately for each role."""
        credits = self.track_credits
        return MemberCredits(
            tuple(dict.fromkeys(name for c in credits for name in c.lyricists)),
            tuple(dict.fromkeys(name for c in credits for name in c.composers)),
        )


RELEASES = (
    Release("2011-04-19", "KR", "Seven Springs of Apink", (
        "Seven Springs Of Apink", "몰라요 (I Don't Know)", "It Girl", "Wishlist", "Boo",
    ), (
        "https://apink-japan.com/musics/11965",
    )),
    Release("2011-06-23", "KR", "It Girl", (
        "It Girl (Remix Ver.)", "It Girl (Original Ver.)", "It Girl (Remix Ver.) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11980",
    )),
    Release("2011-08-03", "OST", "Protect the Boss · Part 1", (
        "우리 그냥 사랑하게 해주세요 (Let Us Just Love)", "Let Us Just Love (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/295329",
    )),
    Release("2011-11-22", "KR", "Snow Pink", (
        "He's my baby", "MY MY", "Yeah", "꿈결처럼 (Like a Dream)", "Prince",
    ), (
        "https://apink-japan.com/musics/11966",
    )),
    Release("2011-12-26", "Collab", "BEAST × Apink", (
        "Skinny Baby",
    ), (
        "https://www.newswire.co.kr/newsRead.php?no=593292",
    )),
    Release("2012-03-14", "Collab", "A Cube for Season · Green", (
        "Love Day", "Love Day (B2UTY Ver.)", "Love Day (Panda Ver.)",
    ), (
        "https://music.bugs.co.kr/album/323944",
    ), members=("Eunji",)),
    Release("2012-04-06", "KR", "It Girl Collection", (
        "It Girl (Original)", "It Girl (Remix)", "It Girl (Remix Inst.)", "Let Us Just Love",
        "Let Us Just Love (Inst.)", "Like a Dream",
    ), (
        "https://musicbrainz.org/release/043b7423-0d5b-471e-b7af-e3b0c03cd557",
    )),
    Release("2012-04-19", "KR", "April 19 · 0419", (
        "4월 19일 (0419)",
    ), (
        "https://apink-japan.com/musics/11981",
    )),
    Release("2012-05-09", "KR", "Une Année", (
        "UNE ANNEE", "HUSH", "고양이 (Cat)", "4월 19일 (0419)", "BUBIBU", "STEP", "BOY", "I GOT YOU",
        "하늘 높이 (Sky High) (Feat. Joker)",
    ), (
        "https://apink-japan.com/musics/11967", "https://en.wikipedia.org/wiki/Une_Ann%C3%A9e",
    )),
    Release("2012-07-06", "KR", "BUBIBU", (
        "BUBIBU (Remix Ver.)", "BUBIBU (Original Ver.)", "BUBIBU (Remix Ver.) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11982",
    )),
    Release("2012-08-28", "OST", "Reply 1997 · Love Story Part 1", (
        "All For You", "All For You (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/339414",
    ), members=("Eunji",)),
    Release("2012-09-04", "OST", "Reply 1997 · Love Story Part 2", (
        "우리 사랑 이대로 (Just the Way We Love)", "우리 사랑 이대로 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/340121",
    ), members=("Eunji",)),
    Release("2013-01-03", "Collab", "A Cube for Season · White", (
        "일년전에 (A Year Ago)", "일년전에 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/353508",
    ), members=("Eunji", "Namjoo")),
    Release("2013-01-07", "Collab", "BEAST × Apink · 5 My Baby", (
        "5 My Baby",
    ), (
        "https://www.newswire.co.kr/newsRead.php?no=673225",
    )),
    Release("2013-02-05", "Collab", "Huh Gak · Little Giant", (
        "헤어질걸 알기에 (with 정은지)",
    ), (
        "https://music.apple.com/kr/album/1101141433",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2013-05-31", "Collab", "A Cube for Season · Blue", (
        "짧은머리 (Short Hair)",
    ), (
        "https://music.bugs.co.kr/album/371483",
    ), members=("Eunji",)),
    Release("2013-07-05", "KR", "Secret Garden", (
        "U You", "NoNoNo", "Lovely Day", "난 니가 필요해 (I Need You)", "Secret Garden", "NoNoNo (Inst.)",
    ), (
        "https://apink-japan.com/musics/11968",
    )),
    Release("2013-12-02", "Collab", "M.I.B · 너부터 잘 해", (
        "너부터 잘 해 (Let's Talk About You) (feat. 윤보미)",
    ), (
        "https://music.apple.com/kr/album/770542950",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2013-12-03", "Collab", "United Cube", (
        "크리스마스 노래 (Christmas Song)",
    ), (
        "https://music.bugs.co.kr/album/400081",
    )),
    Release("2013-12-03", "Collab", "Skoolooks · Apink × B.A.P", (
        "미니 (Mini)",
    ), (
        "https://www.newswire.co.kr/newsRead.php?no=726390",
    ), "mini"),
    Release("2014-01-13", "KR", "Good Morning Baby", (
        "Good Morning Baby", "Good Morning Baby (Inst.)",
    ), (
        "https://apink-japan.com/musics/11983",
    )),
    Release("2014-03-05", "OST", "Three Days · Part 2", (
        "그대라구요 (It's You)",
        "그대라구요 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1811674247",
        "https://www.tenasia.co.kr/article/2014030546614",
    ), members=("Eunji",)),
    Release("2014-03-31", "KR", "Pink Blossom", (
        "SUNDAY MONDAY", "Mr. Chu (On Stage)", "Crystal", "사랑동화 (Love Story)", "So Long", "Mr. Chu",
        "Mr. Chu (On Stage) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11969",
    )),
    Release("2014-06-27", "BnN", "My Darling", (
        "마이달링 (My Darling)", "My Darling (Inst.)",
    ), (
        "https://music.apple.com/us/album/my-darling-single/1626315613",
        "https://www.melon.com/artist/detail.htm?artistId=776470",
    )),
    Release("2014-07-08", "Collab", "A Cube for Season · Sky Blue", (
        "이제 그만 싸우자 (Break Up to Make Up)",
    ), (
        "https://music.bugs.co.kr/album/438950",
    ), members=("Eunji",)),
    Release("2014-10-22", "JP", "NoNoNo", (
        "NoNoNo (JP)", "MyMy (JP)", "NoNoNo (Inst.)", "MyMy (Inst.)",
    ), (
        "https://apink-japan.com/musics/11996",
    )),
    Release("2014-11-24", "KR", "Pink LUV", (
        "LUV", "Wanna Be", "Secret", "천사가 아냐 (I'm Not an Angel)", "동화 같은 사랑 (Once Upon a Time)",
        "LUV (Inst.)", "Good Morning Baby [CD]", "My Darling · BnN [CD]",
    ), (
        "https://apink-japan.com/musics/11970", "https://zh.wikipedia.org/wiki/Apink音樂作品列表",
    )),
    Release("2014-12-17", "JP", "2011–2014 Best of Apink (Korean Ver.)", (
        "I Don’t Know", "MY MY", "BUBIBU", "April 19", "NoNoNo", "HUSH", "It Girl", "U You", "Crystal",
        "Mr. Chu", "Good Morning Baby",
    ), (
        "https://www.universal-music.co.jp/apink/news/2014-11-12/",
    )),
    Release("2015-02-18", "JP", "Mr. Chu", (
        "Mr. Chu(On Stage) (JP)", "HUSH (JP)", "Mr. Chu(On Stage) [Instrumental]", "HUSH [Instrumental]",
    ), (
        "https://apink-japan.com/musics/11997",
    )),
    Release("2015-04-19", "KR", "Promise U", (
        "새끼손가락 (Promise U)", "새끼손가락 (Promise U) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11984",
    )),
    Release("2015-05-11", "Collab", "David Oh · 알아 알아", (
        "알아 알아 (I Know, I Know) (feat. 보미)",
    ), (
        "https://www.tenasia.co.kr/article/2015051357534",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2015-05-20", "JP", "LUV", (
        "Luv (JP)", "Good Morning Baby (JP)", "Luv (Inst.)", "Good Morning Baby (Inst.)",
    ), (
        "https://apink-japan.com/musics/11998",
    )),
    Release("2015-06-02", "Collab", "A Cube for Season · Blue Season 2", (
        "사진 (Photograph)", "사진 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/507628",
    ), members=("Namjoo",)),
    Release("2015-06-16", "OST", "Some Guys, Some Girls · Part 1", (
        "Lovely해",
        "Lovely해 (Acoustic Ver.)",
        "Lovely해 (Inst.)",
        "Lovely해 (Acoustic Ver.) (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1861261821",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2015-07-16", "KR", "Pink Memory", (
        "Remember", "Perfume", "끌려 (Attracted to U)", "Dejavu", "꽃잎점 (Petal)", "What A Boy Wants", "I DO",
        "신기하죠 (A Wonderful Love)", "Remember (Inst.)", "새끼손가락 (Promise U)",
    ), (
        "https://apink-japan.com/musics/11971",
    )),
    Release("2015-08-26", "JP", "Pink Season", (
        "Pink Season", "NoNoNo (JP)", "Bubibu (JP)", "U You (JP)", "モルラヨ (JP)", "Remember (JP)",
        "Mr. Chu (On Stage) (JP)", "MyMy (JP)", "Hush (JP)", "天使じゃない (JP)", "Good Morning Baby (JP)",
        "Luv (JP)", "April 19th (JP)",
    ), (
        "https://www.universal-music.co.jp/apink/products/upch-20400/",
        "https://apink-japan.com/musics/11999",
    )),
    Release("2015-09-24", "Collab", "Yoon Hyun Sang · 밥 한 끼 해요", (
        "밥 한 끼 해요 (Let's Eat Together) (feat. 윤보미)",
    ), (
        "https://music.apple.com/kr/album/1042866056",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2015-10-21", "BnN", "Sugar Man · Part 1", (
        "잊었니",
    ), (
        "https://music.bugs.co.kr/album/20003909",
        "https://tv.jtbc.co.kr/clip/pr10010383/pm10031604/vo10083118/view",
    )),
    Release("2015-10-28", "Collab", "Damiano · Sweet Now", (
        "달다 지금 (Sweet Now) (feat. 남주)",
    ), (
        "https://music.apple.com/us/album/1053317147", "https://music.bugs.co.kr/album/20004927",
        "https://en.wikipedia.org/wiki/Kim_Nam-joo_(singer)",
    ), members=("Namjoo",)),
    Release("2015-12-09", "JP", "Sunday Monday", (
        "Sunday Monday (JP)", "花占い (Petal) [限定盤]", "Sunday Monday (オルゴール Ver.) [限定盤]",
        "Sunday Monday (Inst.)", "花占い (Inst.) [限定盤]",
    ), (
        "https://apink-japan.com/musics/12000", "https://www.universal-music.co.jp/apink/news/2015-10-29/",
    )),
    Release("2016-03-23", "JP", "Brand New Days", (
        "Brand New Days", "YEAH (JP)", "Brand New Days (Inst.)", "YEAH (Inst.)",
    ), (
        "https://apink-japan.com/musics/12001",
    )),
    Release("2016-04-18", "Eunji", "Dream", (
        "하늘바라기 (Hopefully Sky) (Feat. 하림)", "사랑은 바람처럼 (Like the Wind)", "It's OK", "Home",
        "사랑이란 (Love Is)", "하늘바라기 (Hopefully Sky) (Piano Ver.)",
    ), (
        "https://apink-japan.com/musics/11990",
    )),
    Release("2016-04-19", "KR", "The Wave", (
        "네가 손짓해주면 (The Wave)", "네가 손짓해주면 (The Wave) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11985",
    )),
    Release("2016-05-19", "OST", "Entertainer · Part 6", (
        "사랑 앞에서 (A Love Before)",
        "사랑 앞에서 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1546386937",
        "https://www.tenasia.co.kr/article/2016051818584",
    ), members=("Eunji",)),
    Release("2016-07-20", "Collab", "Merry Summer · Summer 11", (
        "우리의 밤은 당신의 낮보다 아름답다 (Our Night Is More Beautiful Than Your Day) · Bomi & Namjoo × Summer 11",
    ), (
        "https://music.bugs.co.kr/album/577255",
        "https://www.melon.com/artist/detail.htm?artistId=776470",
    ), members=("Bomi", "Namjoo")),
    Release("2016-07-21", "Collab", "Plan A · First Episode", (
        "바다 (The Sea)",
    ), (
        "https://music.bugs.co.kr/album/20046396",
    ), members=("Eunji",)),
    Release("2016-08-03", "JP", "Summer Time!", (
        "サマータイム！", "Sunshine Girl", "サマータイム！(Instrumental)", "Sunshine Girl (Inst.)",
    ), (
        "https://apink-japan.com/musics/12002",
    )),
    Release("2016-08-18", "Collab", "Hanhae · 여름, 아이스크림", (
        "여름, 아이스크림 (Eyescream) (feat. 정은지)",
    ), (
        "https://music.apple.com/kr/album/1145197322",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2016-08-28", "OST", "Cinderella and Four Knights · Part 4", (
        "Without You",
        "Without You (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1148101888",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2016-09-26", "KR", "Pink Revolution", (
        "내가 설렐 수 있게 (Only One)", "Oh Yes", "Boom Pow Love", "Fairy", "Drummer Boy", "To. Us", "Ding Dong",
        "Catch me", "네가 손짓해주면 (The Wave)",
    ), (
        "https://apink-japan.com/musics/11972",
    )),
    Release("2016-11-02", "Collab", "MC Mong · U.F.O", (
        "널 너무 사랑해서 (Visual Gangster) (feat. 정은지)",
    ), (
        "https://music.apple.com/kr/album/1655641791",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2016-11-06", "Collab", "Inkigayo Music Crush · Part 1", (
        "내가 예뻐진 이유 (The Reason Why I Got Pretty)",
    ), (
        "https://music.apple.com/kr/album/1859895827",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2016-12-15", "KR", "Dear", (
        "Dear (Whisper) (CD ONLY)", "별의 별 (Cause You're My Star)", "Miss U", "NoNoNo (Ballad Ver.)",
        "내가 설렐 수 있게 (Only One) (R&B Ver.)", "LUV (Ballad Ver.)", "흔한 일 (Cliche)", "잃어버린 조각 (Heaven)",
        "그 봄날, 이 가을 (It's You)", "Mr. Chu (Inst.)", "동화 같은 사랑 (Once Upon a Time) (Inst.)",
        "4월 19일 (0419) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11973",
        "https://music.bugs.co.kr/album/20072044",
    )),
    Release("2016-12-21", "JP", "Pink Doll", (
        "My First Love", "IT GIRL (JP)", "サマータイム！", "Brand New Days", "Shining Star", "Sunshine Girl",
        "甘い恋しようよ", "Yeah (JP)", "ファンファーレ！", "SUNDAY MONDAY (JP)", "花占い (JP)", "If I….",
    ), (
        "https://apink-japan.com/musics/12003", "https://www.universal-music.co.jp/p/UPCH-20432/",
    )),
    Release("2017-02-25", "OST", "Strong Girl Bong-soon · Part 1", (
        "그대란 정원 (You're My Garden)",
        "그대란 정원 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1721100948",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2017-03-29", "JP", "Bye Bye", (
        "Bye Bye", "ぱぴぷぺ PON!", "Bye Bye (Inst.)", "ぱぴぷぺ PON! (Inst.)",
    ), (
        "https://apink-japan.com/musics/12004",
    )),
    Release("2017-04-10", "Eunji", "The Space", (
        "너란 봄 (The Spring) (Feat. 하림)", "처음 느껴본 이별 (First Farewell) (Feat. 곽진언)", "소녀의 소년 (First Love)",
        "서울의 달 (Full Moon)", "너란 봄 (The Spring) (Piano Ver.)",
    ), (
        "https://apink-japan.com/musics/11991",
    )),
    Release("2017-04-19", "KR", "Always", (
        "Always", "Always (Inst.)",
    ), (
        "https://apink-japan.com/musics/11986",
    )),
    Release("2017-06-26", "KR", "Pink Up", (
        "FIVE", "콕콕 (Kok Kok)", "Eyes", "좋아요!(Like!)", "Evergreen", "Always", "FIVE (Inst.)",
    ), (
        "https://apink-japan.com/musics/11974",
    )),
    Release("2017-07-25", "JP", "もっとGO!GO!", (
        "もっとGO!GO!", "I’m in Love", "もっとGO!GO! (Inst.)", "I’m in Love (Inst.)",
    ), (
        "https://apink-japan.com/musics/12005",
    )),
    Release("2017-08-03", "Collab", "Plan A · Third Episode", (
        "오아시스 (Oasis) · Huh Gak × Apink × VICTON",
    ), (
        "https://music.bugs.co.kr/track/30739709",
    )),
    Release("2017-08-14", "BnN", "School 2017 · Part 6", (
        "I Pray 4 You", "I Pray 4 You (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/662838",
    )),
    Release("2017-09-09", "OST", "언제나 내겐 마음을 읽는 친구가 있었다", (
        "마니또 (Manito)",
        "마니또 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1706775011",
        "https://www.topstarnews.net/news/articleView.html?idxno=303780",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2017-11-08", "JP", "Orion", (
        "Orion", "Rainbow", "Orion (Inst.)", "Rainbow (Inst.)",
    ), (
        "https://apink-japan.com/musics/12006",
    )),
    Release("2017-12-27", "JP", "Pink Stories", (
        "Hello Hello", "Bye Bye", "Rainbow", "Darling", "ぱぴぷぺPON!", "もっとGO!GO!", "Love Shoot!", "ダリア",
        "I’m in Love", "Love Forever", "Orion", "Happy Ending",
    ), (
        "https://www.universal-music.co.jp/apink/products/upch-20478/",
    )),
    Release("2018-04-18", "JP", "Apink Single Collection", (
        "NoNoNo (JP)", "Mr. Chu (On Stage) (JP)", "LUV (JP)", "Remember (JP)", "SUNDAY MONDAY (JP)",
        "Brand New Days", "サマータイム！", "My First Love", "Bye Bye", "もっとGO!GO!", "Orion", "Love Forever",
    ), (
        "https://apink-japan.com/musics/12007", "https://www.universal-music.co.jp/apink/products/upch-20482/",
    )),
    Release("2018-04-19", "KR", "Miracle", (
        "기적 같은 이야기 (Miracle)", "기적 같은 이야기 (Miracle) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11975",
        "https://music.bugs.co.kr/track/31038698",
    )),
    Release("2018-05-02", "OST", "Suits · Part 2", (
        "바람 불면 (Stay)",
        "바람 불면 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1745523747",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2018-07-02", "KR", "One & Six", (
        "1도 없어 (I'm So Sick)", "A L R I G H T", "Don't be silly", "별 그리고..(Forever Star)",
        "말보다 너 (Promise Me)", "I Like That Kiss",
    ), (
        "https://apink-japan.com/musics/11976",
    )),
    Release("2018-07-20", "Collab", "Mighty Mouth · 예쁜 여자", (
        "예쁜 여자 (Pretty Girl) (feat. 보미)",
    ), (
        "https://music.apple.com/us/album/1414836269",
        "https://www.tenasia.co.kr/article/2018071649014",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2018-10-17", "Eunji", "혜화 (Hyehwa)", (
        "별 반짝이는 꽃을 위해 (For Hyehwa)", "어떤가요 (Being There)", "계절이 바뀌듯 (Seasons Change)", "상자 (The Box)",
        "신경 쓰여요 (Thinking about You)", "B", "김비서 (Farewell)", "새벽 (Sae-Byuk)",
    ), (
        "https://apink-japan.com/musics/11992",
    )),
    Release("2018-11-05", "BnN", "Matrimonial Chaos · Part 5", (
        "좋겠다 (Wish You Are)", "좋겠다 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/20204407",
    )),
    Release("2019-01-07", "KR", "Percent", (
        "%% (응응 · Eung Eung)", "안아줘요 (Hug Me)", "느낌적인 느낌 (What Are You Doing?)", "줄다리기 (Push&Pull)", "Enough",
        "기억 더하기 (Memories)",
    ), (
        "https://apink-japan.com/musics/11977",
    )),
    Release("2019-02-14", "BnN", "I Hate You Juliet · Part 1", (
        "이상해 (Strange)", "이상해 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/20229313",
    )),
    Release("2019-04-19", "KR", "Everybody Ready?", (
        "Everybody Ready?", "Everybody Ready? (Inst.)",
    ), (
        "https://apink-japan.com/musics/11987",
    )),
    Release("2019-04-30", "Eunji", "Be with Me", (
        "같이 걸어요 (Be with Me) (Duet 10cm)",
    ), (
        "https://apink-japan.com/musics/11993",
    )),
    Release("2019-08-12", "OST", "I Wanna Hear Your Song · Part 1", (
        "Stay With Me (feat. PULLIK)",
        "Stay With Me (Inst.)",
    ), (
        "https://music.apple.com/us/album/1476239856",
        "https://wiki.d-addicts.com/I_Wanna_Hear_Your_Song_OST",
        "https://en.wikipedia.org/wiki/Kim_Nam-joo_(singer)",
    ), members=("Namjoo",)),
    Release("2019-08-21", "Hayoung", "OH!", (
        "Don't Make Me Laugh", "How we do (Duet Babylon)", "Nobody (Feat. Kanto)", "Do You Miss Me?",
        "Worry about nothing",
    ), (
        "https://apink-japan.com/musics/12031",
    )),
    Release("2019-09-22", "Collab", "Running Man · 핑코빛", (
        "PARTY · 지석진 × 이광수 × Apink",
    ), (
        "https://music.bugs.co.kr/album/20278035",
    )),
    Release("2019-10-07", "OST", "Sound of Music · Part 1", (
        "빵빵 (Bang Bang)",
    ), (
        "https://music.apple.com/kr/album/1860649827",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2019-10-14", "OST", "Sound of Music · Part 2", (
        "A Song For Memorize",
    ), (
        "https://music.apple.com/kr/album/1861039332",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2019-10-31", "Collab", "Huh Gak · 이별은 늘 그렇게 (Let You Go)", (
        "이별은 늘 그렇게 (Let You Go) (with 정은지)",
    ), (
        "https://music.apple.com/kr/album/1485699993",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2020-03-07", "Collab", "Sugar Man 3 · Episode 13", (
        "너에게 난 나에게 넌",
    ), (
        "https://music.apple.com/kr/album/1649551127", "https://www.xportsnews.com/article/1244241",
    ), members=("Eunji",)),
    Release("2020-04-13", "KR", "LOOK", (
        "덤더럼 (Dumhdurum)", "Yummy", "Be Myself", "Love is Blind", "Overwrite", "너의 모든 순간을 사랑해 (Moment)",
        "Everybody Ready?",
    ), (
        "https://apink-japan.com/musics/11978",
    )),
    Release("2020-05-07", "OST", "Soul Mechanic · Part 1", (
        "I'm Fine",
        "I'm Fine (Inst.)",
    ), (
        "https://music.apple.com/us/album/1512696842",
        "https://wiki.d-addicts.com/Fix_You_OST",
        "https://en.wikipedia.org/wiki/Oh_Ha-young",
    ), members=("Hayoung",)),
    Release("2020-07-15", "Eunji", "Simple", (
        "Simple is the best", "AWay", "후 (Whoo)", "두고 왔나 봐요 (Stay)", "보습의 중요성 (Moisturising)",
        "느리게 가는 세상 (A Slow Child)",
    ), (
        "https://apink-japan.com/musics/11994",
    )),
    Release("2020-07-31", "Collab", "Cool Summer Project · 운명", (
        "운명 (Destiny) (From 쿨 썸머 프로젝트)",
    ), (
        "https://music.apple.com/kr/album/1525654282",
        "https://www.genie.co.kr/detail/albumInfo?axnm=81524062",
    ), members=("Namjoo",)),
    Release("2020-08-14", "Collab", "Cool Summer Project · 그 여름", (
        "그 여름 (Summer Memories) (From 쿨 썸머 프로젝트)",
    ), (
        "https://music.apple.com/kr/album/1527533129",
        "https://music.bugs.co.kr/album/20343903",
        "https://www.soompi.com/article/1413786wpp/cool-summer-project-reveals-collab-lineups-of-teen-tops-niel-red-velvets-yeri-and-vixxs-ravi-and-more",
    ), members=("Namjoo",)),
    Release("2020-09-01", "Collab", "With a Song", (
        "With a Song",
    ), (
        "https://music.apple.com/kr/album/1562980001",
        "https://en.wikipedia.org/wiki/Oh_Ha-young",
    ), members=("Hayoung",)),
    Release("2020-09-07", "Namjoo", "Bird", (
        "Bird", "Bird (Inst.)",
    ), (
        "https://apink-japan.com/musics/11995",
    )),
    Release("2020-09-27", "OST", "She Is My Type · 너의 밤은 어때", (
        "너의 밤은 어때 (How's Your Night)",
        "너의 밤은 어때 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1533616119",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2020-12-05", "OST", "Start-Up · Part 16", (
        "혼잣말 (To Me)",
        "혼잣말 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1543324474",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2021-03-05", "Collab", "Romance 101 · LOVE DAY (2021)", (
        "LOVE DAY (2021)", "LOVE DAY (2021) (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/4032902",
    ), members=("Eunji",)),
    Release("2021-04-19", "KR", "Thank You", (
        "고마워 (Thank you)", "고마워 (Thank you) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11988",
    )),
    Release("2021-06-10", "OST", "The Stairway of Time · Part 2", (
        "끝에, 우리 (Last Trip)",
        "끝에, 우리 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1571852226",
        "https://www.newswire.co.kr/newsRead.php?no=924995",
    ), members=("Namjoo",)),
    Release("2021-07-20", "OST", "Start Dating · Part 5", (
        "커플 (Couple)",
        "커플 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1787090943",
        "https://en.wikipedia.org/wiki/Oh_Ha-young",
    ), members=("Hayoung",)),
    Release("2021-08-16", "Collab", "Woo Tae Woon × I-ONE · 백신", (
        "백신 (Vaccine) (feat. 보미)",
        "백신 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1581531498",
        "https://en.wikipedia.org/wiki/Yoon_Bo-mi",
    ), members=("Bomi",)),
    Release("2021-09-03", "Collab", "Sarang × Hayoung · Pine Tree", (
        "Pine Tree",
    ), (
        "https://music.apple.com/kr/album/1584814358",
        "https://www.hankyung.com/amp/2021090399415",
    ), members=("Hayoung",)),
    Release("2021-10-29", "OST", "Work Later, Drink Now · Part 2", (
        "인생 한잔 (A Drink of Life)",
        "인생 한잔 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1592457416",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2022-02-14", "KR", "HORN", (
        "Dilemma", "HOLY MOLY", "My oh My", "Nothing", "Red Carpet", "Single Rider", "Free & Love",
        "그날의 봄 (Just Like This)", "Trip", "작은 별 (Dream)", "고마워 (Thank you)",
    ), (
        "https://apink-japan.com/musics/11979",
    )),
    Release("2022-04-19", "KR", "I Want You to Be Happy", (
        "나만 알면 돼 (I want you to be happy)", "나만 알면 돼 (I want you to be happy) (Inst.)",
    ), (
        "https://apink-japan.com/musics/11989",
    )),
    Release("2022-04-30", "OST", "Musical Midnight Sun", (
        "너라는 멜로디 (A Melody Called You) · 온유 × 김남주",
        "그런 날이 오게 될까? (Will Such a Day Come?) · 김남주",
    ), (
        "https://music.apple.com/kr/album/1621699771",
        "https://en.wikipedia.org/wiki/Kim_Nam-joo_(singer)",
    ), members=("Namjoo",)),
    Release("2022-05-20", "Eunji", "그 중에 그대를 만나 (Meet him among them)", (
        "그 중에 그대를 만나", "그 중에 그대를 만나 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/4075914",
        "https://music.apple.com/us/album/meet-him-among-them-single/1625280001",
    )),
    Release("2022-06-22", "Collab", "New Festa · Episode 3", (
        "보라빛 향기 (Violet Fragrance) · 윤상 × 보미",
    ), (
        "https://music.apple.com/kr/album/1631072465", "https://music.bugs.co.kr/track/6166096",
    ), members=("Bomi",)),
    Release("2022-07-12", "CHOBOM", "Copycat", (
        "Copycat", "Oscar", "Feel Something",
    ), (
        "https://apink-japan.com/musics/12008",
    )),
    Release("2022-11-11", "Eunji", "log", (
        "나에게로 떠나는 여행 (Journey For Myself)", "흰수염고래 (Blue Whale)", "꿈 (Dream)", "사랑을 위하여 (For Love)",
        "서른 즈음에 (About Thirty)",
    ), (
        "https://apink-japan.com/musics/12962",
    )),
    Release("2022-11-28", "OST", "Themselves · Chapter 1", (
        "첫 눈에 멜로디 (Melody at First Sight)",
    ), (
        "https://music.apple.com/kr/album/1656025230", "https://music.bugs.co.kr/album/20530677",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2022-12-21", "CHOBOM", "난 너로 채워진다 (You are the inspiration)", (
        "난 너로 채워진다 (다줄거야 답가)", "난 너로 채워진다 (다줄거야 답가) (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/20535903", "https://music.apple.com/us/song/1660704533",
    )),
    Release("2023-04-05", "KR", "SELF", (
        "D N D", "Withcha", "Me, Myself & I", "Candy", "나만 알면 돼 (I want you to be happy)",
    ), (
        "https://apink-japan.com/musics/13372",
    )),
    Release("2023-05-16", "OST", "My Love · Kyuhyun × Eunji", (
        "우리 사랑 이대로 (Still Our Love Continue)",
        "우리 사랑 이대로 (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1688154512", "https://music.bugs.co.kr/album/4086564",
    ), members=("Eunji",)),
    Release("2023-12-11", "KR", "Pink Christmas", (
        "PINK CHRISTMAS",
    ), (
        "https://apink-japan.com/musics/14283",
    )),
    Release("2024-03-18", "Namjoo", "BAD", (
        "Mirror, Mirror (Narr. Daniel Henney)", "BAD", "Ridin' Out",
    ), (
        "https://apink-japan.com/musics/14863",
    )),
    Release("2024-04-19", "KR", "Wait Me There", (
        "Wait Me There (기억, 그 아름다움)", "Wait Me There (기억, 그 아름다움) (Inst.)",
    ), (
        "https://apink-japan.com/musics/15047",
    )),
    Release("2024-07-02", "Chorong", "모르시나요 (Fallin')", (
        "모르시나요 (Fallin')", "모르시나요 (Fallin') (Inst.)",
    ), (
        "https://apink-japan.com/musics/15291",
        "https://music.bugs.co.kr/album/20653060", "https://www.youtube.com/watch?v=p4An4H8n5ic",
    )),
    Release("2024-07-13", "OST", "Miss Night and Day · Part 5", (
        "Stay",
        "Stay (Inst.)",
    ), (
        "https://music.apple.com/kr/album/1756063970",
        "https://en.wikipedia.org/wiki/Jung_Eun-ji",
    ), members=("Eunji",)),
    Release("2025-03-16", "Eunji", "Couple", (
        "커플 (Couple) - 정은지, 서인국",
    ), (
        "https://apink-japan.com/musics/18543", "https://www.xportsnews.com/article/1975059",
    )),
    Release("2025-04-19", "KR", "Tap Clap", (
        "Tap Clap", "Tap Clap (Inst.)",
    ), (
        "https://apink-japan.com/musics/18727", "https://www.yna.co.kr/view/AKR20250419019900005",
    )),
    Release("2025-08-18", "Eunji", "나오늘생일이다? (Today is my birthday)", (
        "나오늘생일이다?", "나오늘생일이다? (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/4125625",
        "https://music.apple.com/us/album/today-is-my-birthday-single/1833854026",
    )),
    Release("2025-10-15", "Collab", "Mavis · MARTINI", (
        "MARTINI (feat. Kim Nam Joo & OTWO)",
    ), (
        "https://music.apple.com/kr/album/1843652862",
        "https://www.youtube.com/watch?v=zdy6FEbOSSM",
    ), members=("Namjoo",)),
    Release("2026-01-05", "KR", "RE : LOVE", (
        "Love Me More", "Fizzy Soda", "Birthday Cake", "Sunshine", "손을 잡아줘",
    ), (
        "https://apink-japan.com/musics/20264", "https://www.yna.co.kr/view/AKR20260105041500005",
    )),
    Release("2026-02-03", "Eunji", "앵무새 (Parrot)", (
        "앵무새", "앵무새 (Inst.)",
    ), (
        "https://music.bugs.co.kr/album/4139850", "https://music.apple.com/us/song/1873167899",
    )),
    Release("2026-04-19", "KR", "15th Season", (
        "15th Season",
    ), (
        "https://music.bugs.co.kr/album/4145651", "https://apink-japan.com/musics/20642",
    )),
    Release("2026-07-08", "Collab", "Lee Shin Hyuk · 소풍과 안부", (
        "소풍과 안부 (A Basket, a Mat, and Crumbs) (feat. 정은지)",
    ), (
        "https://music.apple.com/kr/album/6783177251",
        "https://enews.imbc.com/News/RetrieveNewsInfo/510878",
    ), members=("Eunji",)),
    Release("2026-08-11", "Eunji", "Summer, I", (
        "파도 (i love LOVE)", "NO FIGHT", "링귀니", "바람따라", "다시 못 만날 것 같아", "낭만파티", "사랑이 지나간 자리",
    ), (
        "https://apink-japan.com/musics/21089", "https://www.yna.co.kr/amp/view/AKR20260810133100005",
        "https://www.melon.com/album/detail.htm?albumId=14435771",
    )),
    Release("2026-12-01", "Collab", "2026 Winter With US : Christmas Recipe", (
        "크리스마스 레시피 (Christmas Recipe) · Apink (Chorong, Bomi, Namjoo, Hayoung) × Whee In × HUI",
        "Christmas Candlelight · Apink (Chorong, Bomi, Namjoo, Hayoung)",
        "Close To Midnight (23:59) · Whee In", "My Winter · HUI",
    ), (
        "https://www.melon.com/album/detail.htm?albumId=15221034",
        "https://www.genie.co.kr/detail/albumInfo?axnm=88528151",
        "https://www.youtube.com/watch?v=892xelXEnvw",
    ), members=("Chorong", "Bomi", "Namjoo", "Hayoung")),
    Release("2026-12-05", "Collab", "’95 MBC Seoul Gayoje · Preliminary", (
        "서시 (Prelude) · 정은지",
    ), (
        "https://music.apple.com/kr/album/6842373349",
        "https://kiosknews.app/article/b8ae54f279e01044",
    ), members=("Eunji",)),
    Release("2026-12-12", "Collab", "’95 MBC Seoul Gayoje · Final Side A", (
        "넌 그렇게 살지 마 (Don't Live Like That) · 정은지",
    ), (
        "https://music.apple.com/kr/album/6845930543",
        "https://www.jemin.com/news/articleView.html?idxno=851354",
    ), members=("Eunji",)),
)


# Key by release and exact edition so a lyric credit never leaks to an instrumental,
# another language's adaptation or a similarly titled track. Cross-checks:
# https://kpop-universe.kr/en/g/apink/park-chorong/credits/
# https://kpop-universe.kr/en/g/apink/jung-eunji/credits/
# https://namu.moe/w/Apink (자작곡)
_CHORONG = MemberCredits(("Chorong",))
_BOMI = MemberCredits(("Bomi",))
_EUNJI = MemberCredits(("Eunji",))
_EUNJI_BOTH = MemberCredits(("Eunji",), ("Eunji",))
_NAMJOO = MemberCredits(("Namjoo",))
_HAYOUNG = MemberCredits(("Hayoung",))
_FIVE = ("Chorong", "Bomi", "Eunji", "Namjoo", "Hayoung")
_SIX = (*_FIVE, "Naeun")
_WRITING = {
    "2012-04-19": {"4월 19일 (0419)": _CHORONG},
    "2012-05-09": {"4월 19일 (0419)": _CHORONG},
    "2014-03-31": {"사랑동화 (Love Story)": _CHORONG, "So Long": _CHORONG},
    "2014-11-24": {"Wanna Be": _CHORONG},
    "2014-12-17": {"April 19": _CHORONG},  # Korean recording on the Japanese compilation
    "2015-04-19": {"새끼손가락 (Promise U)": _EUNJI_BOTH},
    "2015-07-16": {
        "Dejavu": _CHORONG, "What A Boy Wants": _HAYOUNG, "새끼손가락 (Promise U)": _EUNJI_BOTH,
    },
    "2016-04-18": {
        "하늘바라기 (Hopefully Sky) (Feat. 하림)": _EUNJI_BOTH,
        "하늘바라기 (Hopefully Sky) (Piano Ver.)": _EUNJI_BOTH,
    },
    "2016-04-19": {"네가 손짓해주면 (The Wave)": _CHORONG},
    "2016-09-26": {"To. Us": _CHORONG, "네가 손짓해주면 (The Wave)": _CHORONG},
    "2016-12-15": {
        "Dear (Whisper) (CD ONLY)": MemberCredits(_SIX, _SIX),
        "흔한 일 (Cliche)": MemberCredits(("Chorong", "Naeun")),
        "잃어버린 조각 (Heaven)": MemberCredits(("Bomi", "Namjoo")),
        "그 봄날, 이 가을 (It's You)": MemberCredits(("Eunji", "Hayoung")),
    },
    "2017-04-10": {"소녀의 소년 (First Love)": _EUNJI, "서울의 달 (Full Moon)": _EUNJI},
    "2017-06-26": {"Eyes": _CHORONG},
    "2018-04-19": {"기적 같은 이야기 (Miracle)": MemberCredits(("Chorong",), ("Eunji",))},
    "2018-07-02": {"Don't be silly": _CHORONG, "별 그리고..(Forever Star)": _NAMJOO},
    "2018-10-17": {
        "별 반짝이는 꽃을 위해 (For Hyehwa)": MemberCredits(composers=("Eunji",)),
        "어떤가요 (Being There)": _EUNJI_BOTH, "계절이 바뀌듯 (Seasons Change)": _EUNJI_BOTH,
        "상자 (The Box)": _EUNJI, "신경 쓰여요 (Thinking about You)": _EUNJI,
        "B": _EUNJI_BOTH, "김비서 (Farewell)": _EUNJI_BOTH, "새벽 (Sae-Byuk)": _EUNJI_BOTH,
    },
    "2019-01-07": {"Enough": _CHORONG},
    "2019-04-19": {"Everybody Ready?": _EUNJI},
    "2019-04-30": {"같이 걸어요 (Be with Me) (Duet 10cm)": _EUNJI_BOTH},
    "2019-08-21": {"Worry about nothing": _HAYOUNG},
    # https://music.bugs.co.kr/track/31716426 and https://music.bugs.co.kr/track/31720464
    "2019-10-07": {"빵빵 (Bang Bang)": _EUNJI_BOTH},
    "2019-10-14": {"A Song For Memorize": _EUNJI_BOTH},
    "2020-04-13": {"너의 모든 순간을 사랑해 (Moment)": _CHORONG, "Everybody Ready?": _EUNJI},
    "2020-07-15": {
        "Simple is the best": _EUNJI, "AWay": _EUNJI, "후 (Whoo)": _EUNJI,
        "두고 왔나 봐요 (Stay)": _EUNJI, "보습의 중요성 (Moisturising)": _EUNJI,
        "느리게 가는 세상 (A Slow Child)": _EUNJI_BOTH,
    },
    "2021-04-19": {"고마워 (Thank you)": _BOMI},
    "2022-02-14": {
        "HOLY MOLY": MemberCredits(("Naeun",)),  # https://music.bugs.co.kr/track/6146934
        "Free & Love": _CHORONG, "그날의 봄 (Just Like This)": _NAMJOO, "Trip": _HAYOUNG,
        "작은 별 (Dream)": _EUNJI_BOTH, "고마워 (Thank you)": _BOMI,
    },
    # https://music.bugs.co.kr/track/6195366 and https://music.bugs.co.kr/album/4085185
    "2022-04-19": {"나만 알면 돼 (I want you to be happy)": MemberCredits(_FIVE)},
    "2023-04-05": {
        "Me, Myself & I": _CHORONG, "Candy": _NAMJOO,
        "나만 알면 돼 (I want you to be happy)": MemberCredits(_FIVE),
    },
    "2023-12-11": {"PINK CHRISTMAS": MemberCredits(("Eunji", "Namjoo"))},  # Bugs 6225523
    "2024-04-19": {"Wait Me There (기억, 그 아름다움)": _CHORONG},
    "2025-04-19": {"Tap Clap": _NAMJOO},
    "2025-08-18": {"나오늘생일이다?": _EUNJI_BOTH},  # https://music.bugs.co.kr/track/6336890
    "2026-08-11": {
        "파도 (i love LOVE)": _EUNJI_BOTH, "NO FIGHT": _EUNJI, "바람따라": _EUNJI_BOTH,
        "다시 못 만날 것 같아": _EUNJI, "낭만파티": _EUNJI_BOTH, "사랑이 지나간 자리": _EUNJI_BOTH,
    },
    "2026-12-01": {"Christmas Candlelight · Apink (Chorong, Bomi, Namjoo, Hayoung)": _CHORONG},
}

