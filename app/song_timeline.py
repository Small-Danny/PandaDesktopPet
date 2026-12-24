"""Offline stories keyed by the release date or the date of a milestone."""
from unicodedata import normalize

from app.apink_catalog import RELEASES, MemberCredits

_LANGS = ("zh_TW", "ko", "en")
_EVENTS = {
    "2011-04-21": "M Countdown · 몰라요",
    "2012-01-05": "MY MY · M Countdown",
    "2013-04-19": "April 19 · 2nd Anniversary",
    "2013-04-23": "Apink · 7 → 6",
    "2014-04-19": "Pink Panda · 3rd Anniversary",
    "2015-01-30": "Pink Paradise",
    "2015-08-22": "Pink Island",
    "2016-12-17": "Pink Party",
    "2018-01-12": "Pink Space",
    "2019-01-05": "Pink Collection · Red & White",
    "2020-02-01": "Welcome to Pink World",
    "2020-04-19": "Moment · 9th Anniversary",
    "2021-12-31": "Pink Eve",
    "2022-04-08": "Apink · 6 → 5",
    "2023-04-15": "Pink Drive · Seoul",
    "2023-04-19": "Candy · 12th Anniversary",
    "2024-12-21": "Pink Christmas · Seoul",
    "2025-02-01": "Pink New Year · Taipei",
    "2025-07-07": "With US Entertainment",
    "2026-01-15": "Love Me More · M Countdown",
    "2026-02-21": "The Origin : APINK · Seoul",
    "2026-03-07": "The Origin : APINK · Taipei",
    "2026-03-21": "The Origin : APINK · Macau",
    "2026-04-04": "The Origin : APINK · Singapore",
    "2026-04-11": "The Origin : APINK · Kaohsiung",
    "2026-04-20": "The Origin : APINK · Hong Kong",
    "2026-05-03": "The Origin : APINK · Kuala Lumpur",
    "2026-05-10": "The Origin : APINK · Manila",
    "2026-11-14": "Eunji · Summer, I · Taipei",
    "2026-12-15": "Apink Diary · EP.34",
}

_REFERENCES = {
    "2011-04-21": "https://en.wikipedia.org/wiki/Apink",
    "2011-11-22": "https://www.edaily.co.kr/News/Read?mediaCodeNo=258&newsId=01508806599394768",
    "2012-01-05": "https://www.edaily.co.kr/News/Read?mediaCodeNo=258&newsId=01508806599394768",
    "2012-04-19": "https://www.soompi.com/article/491289wpp/a-pink-shares-a-special-thank-you-video-for-their-second-anniversary",
    "2013-04-19": "https://www.youtube.com/watch?v=ouiu6RHXP40",
    "2013-04-23": "https://en.wikipedia.org/wiki/Apink",
    "2014-01-13": "https://www.youtube.com/watch?v=SshpsY8GILg",
    "2014-04-19": "https://www.soompi.com/article/612883wpp/a-pink-will-hold-their-postponed-fan-meeting-on-june-14",
    "2015-01-30": "https://en.wikipedia.org/wiki/Apink",
    "2015-08-22": "https://en.wikipedia.org/wiki/Apink",
    "2016-12-17": "https://en.wikipedia.org/wiki/Apink",
    "2016-12-15": "https://www.topstarnews.net/news/articleView.html?idxno=614906",
    "2017-04-19": "https://www.soompi.com/article/974771wpp/watch-apink-says-will-always-fans-mv-commemorating-6th-anniversary",
    "2017-08-03": "https://en.wikipedia.org/wiki/Apink",
    "2018-01-12": "https://en.wikipedia.org/wiki/Apink",
    "2019-01-05": "https://en.wikipedia.org/wiki/Apink",
    "2020-02-01": "https://www.fnnews.com/news/202002031042054549",
    "2020-04-13": "https://www.soompi.com/article/1395140wpp/watch-apink-thanks-fans-on-9th-anniversary-with-touching-video-for-new-fan-song",
    "2020-04-19": "https://www.soompi.com/article/1395140wpp/watch-apink-thanks-fans-on-9th-anniversary-with-touching-video-for-new-fan-song",
    "2021-04-19": "https://www.soompi.com/article/1456619wpp/apink-to-release-special",
    "2021-12-31": "https://www.starnewskorea.com/music/2022/01/03/2022010310135366959",
    "2022-04-08": "https://en.wikipedia.org/wiki/Apink",
    "2023-04-15": "https://www.ytn.co.kr/_ln/0117_202304171020248621",
    "2023-04-19": "https://www.youtube.com/watch?v=pSByxxm_gaI",
    "2023-12-11": "https://en.wikipedia.org/wiki/Apink",
    "2024-07-02": "https://m.ekn.kr/view.php?key=20240702001430042",
    "2024-12-21": "https://en.wikipedia.org/wiki/Apink",
    "2025-02-01": "https://showoffice.com.tw/news?uid=NpfnfnoCJk",
    "2025-07-07": "https://enews.imbc.com/News/RetrieveNewsInfo/467814",
    "2026-01-15": "https://m.nocutnews.co.kr/news/6457474",
    "2026-02-21": "https://circlechart.kr/page_article/view.circle?idx=25885&sgenre=perform",
    "2026-03-07": "https://news.nextapple.com/entertainment/20260308/B317E8316AF86B3F2AAA67728906891D",
    "2026-03-21": "https://www.macaotourism.gov.mo/en/events/whatson/12990",
    "2026-04-04": "https://www.youtube.com/watch?v=LUjXO5gCn4k",
    "2026-04-11": "https://kklivetw.kktix.cc/events/iofer",
    "2026-04-20": "https://tix-get-go.kktix.cc/events/apink-2026-hk",
    "2026-05-03": "https://xuan.com.my/freebies/apink",
    "2026-05-10": "https://www.starnewskorea.com/star/2026/05/11/2026051107365788616",
    "2026-11-14": "https://news.jtbc.co.kr/article/NB12329202",
    "2026-12-15": "https://www.youtube.com/watch?v=Os8cFxq5Qbs",
}

_STORIES = {
    "2011-04-19": (
        "I Don’t Know · 4 月 19 日，Apink 帶著首張迷你專輯《Seven Springs of Apink》出道，主打歌就是這一首。",
        "I Don’t Know · 4월 19일, 에이핑크는 첫 미니 앨범 《Seven Springs of Apink》의 타이틀곡 ‘몰라요’로 데뷔했어요.",
        "I Don’t Know · Apink debuted on April 19 with this lead single from their first EP, Seven Springs of Apink.",
    ),
    "2011-04-21": (
        "首張迷你專輯推出兩天後，七位成員登上出道舞台。",
        "첫 음반 발매 이틀 뒤 일곱 멤버가 데뷔 무대에 올랐어요.",
        "Two days after the EP arrived, all seven members took the stage for their debut.",
    ),
    "2011-06-23": (
        "同一首歌聽兩次，先是混音版，接著是出道迷你專輯裡的原版。",
        "리믹스에 이어 데뷔 앨범에 실린 원곡을 들을 수 있어요.",
        "The remix comes first, followed by the recording from the debut EP.",
    ),
    "2011-08-03": (
        "出道不久，Apink 就為韓劇《守護老闆》唱了第一波原聲帶。",
        "데뷔 첫해 드라마 ‘보스를 지켜라’ OST의 첫 주자로 나섰어요.",
        "Apink opened the soundtrack series for Protect the Boss in their debut year.",
    ),
    "2011-11-22": (
        "〈MY MY〉排在第二首。隔年一月，它替 Apink 拿下第一座音樂節目冠軍。",
        "두 번째 곡 ‘MY MY’로 이듬해 1월 첫 음악 방송 1위를 했어요.",
        "Track two, MY MY, earned Apink their first music show win the following January.",
    ),
    "2011-12-26": (
        "還記得那支校服廣告嗎？這是 Apink 與 BEAST 一起拍的宣傳 MV。",
        "에이핑크와 비스트가 교복 광고 뮤직비디오에서 만났어요.",
        "This school uniform campaign brought Apink and BEAST together in a music video.",
    ),
    "2012-01-05": (
        "Apink 憑〈MY MY〉首度獲得音樂節目冠軍。",
        "‘MY MY’로 첫 음악 방송 1위를 차지했어요.",
        "MY MY earned Apink their first music show trophy.",
    ),
    "2012-03-14": (
        "恩地和梁耀燮在白色情人節合唱〈Love Day〉。想聽恩地的獨唱，可以找第三首 Panda 版。",
        "화이트데이에 양요섭과 은지가 함께 불렀어요. 세 번째 트랙은 은지 혼자 부른 Panda 버전이에요.",
        "Eunji and Yang Yoseop sang together for White Day. Track three is Eunji’s solo Panda version.",
    ),
    "2012-04-06": (
        "這張數位選輯把〈It Girl〉的三個版本排在一起，還收錄了出道年的戲劇插曲。",
        "‘It Girl’ 세 버전과 데뷔 첫해 부른 드라마 OST를 모았어요.",
        "This digital collection pairs three versions of It Girl with a drama theme from the group’s debut year.",
    ),
    "2012-04-19": (
        "歌名藏著出道日。這首歌是 Apink 送給歌迷的一週年禮物，兩週年的感謝影片也用了它。",
        "데뷔 날짜를 제목에 담은 1주년 팬송이에요. 2주년 감사 영상에도 이 곡이 흘러나와요.",
        "Named for their debut date, this first-anniversary gift to fans returned in the group’s second-anniversary video.",
    ),
    "2012-05-09": (
        "第一張韓語正規專輯以同名曲開場，接著是〈HUSH〉。一週年紀念曲排在第四首。",
        "첫 정규 앨범은 동명의 곡으로 시작해 ‘HUSH’로 이어져요. 1주년 팬송은 4번 트랙이에요.",
        "The title of the first Korean studio album also names its opener. HUSH follows, with April 19 at track four.",
    ),
    "2012-07-06": (
        "在《Une Année》排第五的歌，兩個月後以混音版打頭陣再次發行。",
        "정규 1집 5번 트랙이 두 달 뒤 리믹스 싱글로 돌아왔어요.",
        "The fifth track on Une Année returned two months later as a remix single.",
    ),
    "2012-08-28": (
        "《請回答 1997》的兩位主角恩地和徐仁國，把 Cool 的〈All For You〉唱成了情歌對唱。",
        "‘응답하라 1997’의 두 주인공 은지와 서인국이 쿨의 ‘All For You’를 듀엣으로 다시 불렀어요.",
        "Reply 1997 co-stars Eunji and Seo In-guk reinterpreted Cool’s All For You as a duet.",
    ),
    "2012-09-04": (
        "〈All For You〉推出一週後，恩地和徐仁國再度為《請回答 1997》合唱。",
        "‘All For You’가 나온 지 일주일 만에 은지와 서인국이 ‘응답하라 1997’의 두 번째 듀엣을 들려줬어요.",
        "A week after All For You, Eunji and Seo In-guk returned with a second duet for Reply 1997.",
    ),
    "2013-01-03": (
        "這首冬日企劃曲由恩地、南珠和 BEAST 的張賢勝三人合唱。",
        "은지와 남주가 비스트의 장현승과 함께 부른 겨울 프로젝트 곡이에요.",
        "Eunji and Namjoo joined BEAST’s Jang Hyunseung for this winter trio.",
    ),
    "2013-01-07": (
        "繼〈Skinny Baby〉之後，Apink 和 BEAST 再次合作演出校服廣告 MV。",
        "‘Skinny Baby’에 이어 비스트와 다시 만난 교복 광고 뮤직비디오예요.",
        "This second school uniform video reunited Apink with BEAST after Skinny Baby.",
    ),
    "2013-02-05": (
        "恩地參與許閣專輯《Little Giant》，兩人對唱這首抒情歌。",
        "허각의 앨범 ‘Little Giant’에서 은지가 듀엣으로 함께했어요.",
        "Eunji joined Huh Gak for a duet on his album Little Giant.",
    ),
    "2013-04-19": (
        "兩週年影片再度響起一週年粉絲頌〈4月19日〉，畫面配上初瓏寫給歌迷的話。",
        "2주년 감사 영상에는 1주년 팬송 ‘4월 19일’과 초롱이 쓴 글이 함께 담겼어요.",
        "The second-anniversary video paired Chorong’s message with April 19, the fan song from the first anniversary.",
    ),
    "2013-04-23": (
        "洪瑜暻離團，Apink 以六人陣容繼續活動。",
        "홍유경이 탈퇴하고 여섯 명으로 활동을 이어갔어요.",
        "Hong Yookyung left the group. Apink continued as six.",
    ),
    "2013-05-31": (
        "恩地和許閣在〈短髮〉裡對唱。隔年兩人又回到同一系列，推出天藍色篇。",
        "은지와 허각이 ‘짧은머리’를 함께 불렀어요. 이듬해에는 같은 시리즈의 하늘색 편으로 돌아왔어요.",
        "Eunji paired up with Huh Gak for Short Hair. The two returned for Sky Blue the following year.",
    ),
    "2013-07-05": (
        "〈U You〉揭開序幕。第二首〈NoNoNo〉隔年成了 Apink 在日本出道的單曲。",
        "‘U You’ 다음에 나오는 ‘NoNoNo’는 이듬해 일본 데뷔 싱글이 됐어요.",
        "U You opens the EP. The next song, NoNoNo, became the group’s Japanese debut single a year later.",
    ),
    "2013-12-02": (
        "普美為嘻哈團體 M.I.B 的單曲獻聲。",
        "보미가 힙합 그룹 M.I.B의 싱글에 피처링했어요.",
        "Bomi featured on this single by hip-hop group M.I.B.",
    ),
    "2013-12-03": (
        "Apink 和 4Minute、BEAST、BTOB 等 Cube 歌手一起錄了聖誕歌。",
        "포미닛, 비스트, 비투비 등과 함께 부른 큐브의 캐럴이에요.",
        "Apink joined 4Minute, BEAST, BTOB and other Cube artists for a carol.",
    ),
    "mini": (
        "Apink 和 B.A.P 在校服廣告 MV 裡跳起「Mini 舞」，上身動作小，重點都在手臂。",
        "에이핑크와 B.A.P가 교복 광고에서 선보인 미니 댄스는 상체를 거의 움직이지 않고 팔로 포인트를 줘요.",
        "In this school uniform video, Apink and B.A.P keep their torsos still and let their arms do the Mini dance.",
    ),
    "2014-01-13": (
        "這首粉絲頌紀念出道一千天，年底又收在日本發行的韓語精選輯最後一軌。",
        "데뷔 1,000일 기념 팬송이에요. 연말에 일본에서 나온 한국어 베스트 앨범의 마지막 곡이기도 해요.",
        "This fan song celebrated 1,000 days since debut. It also closed December’s Korean-language compilation in Japan.",
    ),
    "2014-03-05": (
        "恩地為韓劇《Three Days》獻唱，這是她第一首個人演唱的電視劇原聲帶。",
        "은지가 드라마 ‘쓰리데이즈’를 위해 부른 첫 솔로 드라마 OST예요.",
        "Recorded for Three Days, this was Eunji’s first solo song for a drama soundtrack.",
    ),
    "2014-03-31": (
        "Mr. Chu · 這首歌收錄在 3 月 31 日發行的《Pink Blossom》。同年 11 月又有了《Pink LUV》。",
        "Mr. Chu · 3월 31일에 나온 《Pink Blossom》에 실린 곡이에요. 같은 해 11월에는 《Pink LUV》가 나왔어요.",
        "Mr. Chu · This song appeared on Pink Blossom on March 31. Pink LUV followed that November.",
    ),
    "2014-04-19": (
        "這一年的千日粉絲頌〈Good Morning Baby〉在 1 月 13 日發行。世越號事故後，三週年見面會延期至 6 月 14 日。",
        "1월 13일에 데뷔 1,000일 팬송 ‘Good Morning Baby’가 나왔어요. 세월호 참사로 3주년 팬미팅은 6월 14일로 미뤄졌어요.",
        "Good Morning Baby marked 1,000 days since debut on its January 13 release. After the Sewol ferry disaster, the anniversary fan meeting moved to June 14.",
    ),
    "2014-06-27": (
        "普美與南珠組成 Apink 首支小分隊 Apink BnN，以〈My Darling〉出道。這首歌也收錄在《Pink LUV》實體版。",
        "에이핑크 첫 유닛 Apink BnN의 보미와 남주는 ‘마이달링’으로 데뷔했어요. ‘Pink LUV’ CD에도 실렸어요.",
        "Bomi and Namjoo debuted as Apink’s first unit, Apink BnN, with My Darling. The duet also appears on the Pink LUV CD.",
    ),
    "2014-07-08": (
        "從藍色到天藍色，恩地和許閣又合作了一首夏日對唱。",
        "파란색에 이어 하늘색으로 만난 은지와 허각의 여름 듀엣이에요.",
        "After Blue, Eunji and Huh Gak reunited for another summer duet on Sky Blue.",
    ),
    "2014-10-22": (
        "日本出道單曲的兩面，分別是〈NoNoNo〉與〈MY MY〉的日語版。",
        "일본 데뷔 싱글에는 ‘NoNoNo’와 ‘MY MY’의 일본어 버전이 실렸어요.",
        "The Japanese debut paired new Japanese recordings of NoNoNo and MY MY.",
    ),
    "2014-11-24": (
        "數位版收錄六軌。實體版還可聽到〈Good Morning Baby〉與普美、南珠的〈My Darling〉。",
        "디지털판은 여섯 트랙이에요. CD에는 ‘Good Morning Baby’와 보미와 남주의 ‘My Darling’도 있어요.",
        "The six digital tracks are joined on CD by Good Morning Baby and BnN’s My Darling.",
    ),
    "2014-12-17": (
        "在日本發行的這張精選輯，十一首歌都以韓文演唱。",
        "일본에서 발매한 베스트 앨범이지만 열한 곡 모두 한국어로 불렀어요.",
        "All eleven songs on this Japanese compilation are sung in Korean.",
    ),
    "2015-01-30": (
        "首場專場演唱會在首爾奧林匹克公園登場，連唱兩晚。",
        "서울 올림픽공원에서 이틀 동안 첫 단독 콘서트를 열었어요.",
        "The group’s first solo concert ran for two nights at Olympic Park in Seoul.",
    ),
    "2015-02-18": (
        "日語版〈Mr. Chu〉採用 On Stage 版本，和〈HUSH〉配成一張單曲。",
        "일본어 싱글에서는 ‘Mr. Chu’의 On Stage 버전과 ‘HUSH’를 함께 들을 수 있어요.",
        "The Japanese single pairs the On Stage version of Mr. Chu with HUSH.",
    ),
    "2015-04-19": (
        "四週年的約定也收在《Pink Memory》最後一軌。",
        "4주년 팬송은 정규 2집의 마지막 곡으로도 실렸어요.",
        "The fourth-anniversary song also closes Pink Memory.",
    ),
    "2015-05-11": (
        "普美參與 David Oh 的出道曲，以木吉他伴奏對唱。",
        "보미가 데이비드오의 데뷔곡에 참여해 어쿠스틱 듀엣을 들려줬어요.",
        "Bomi joined David Oh on his debut song, an acoustic guitar duet.",
    ),
    "2015-05-20": (
        "兩首原本在韓國相隔十個月推出的歌，在這張日語單曲裡相遇。",
        "한국에서 열 달 간격으로 나온 두 곡이 일본 싱글 한 장에 담겼어요.",
        "LUV and Good Morning Baby came out ten months apart in Korea and share a single in Japan.",
    ),
    "2015-06-02": (
        "藍色篇的第二季換了搭檔，南珠和 BTOB 的陸星材合唱〈照片〉。",
        "파란색 두 번째 시즌에는 남주와 비투비 육성재가 ‘사진’을 불렀어요.",
        "Blue Season 2 brought together a new pair, Namjoo and BTOB’s Yook Sungjae.",
    ),
    "2015-06-16": (
        "普美與任瑟雍為綜藝節目《썸남썸녀》合唱，另收錄原聲版。",
        "보미와 임슬옹이 예능 ‘썸남썸녀’를 위해 함께 불렀어요. 어쿠스틱 버전도 담겼어요.",
        "Bomi and Lim Seul-ong share this duet for the variety show Some Guys, Some Girls, with an acoustic version included.",
    ),
    "2015-07-16": (
        "〈Remember〉的歌聲揭開夏天，第九軌換成伴奏，能聽清楚同一首歌的編曲。",
        "‘Remember’로 문을 열고 9번 트랙에서 같은 곡의 반주를 들려줘요.",
        "Remember opens the album. Track nine brings the arrangement back without the vocals.",
    ),
    "2015-08-22": (
        "第二次專場演唱會在首爾蠶室室內體育館連唱兩天。",
        "두 번째 단독 콘서트로 잠실실내체육관에서 이틀간 팬들을 만났어요.",
        "Apink played two nights at Jamsil Indoor Stadium for their second concert.",
    ),
    "2015-08-26": (
        "首張日專橫跨多個時期，從〈몰라요〉到當年夏天才推出的〈Remember〉都有日語版。",
        "첫 일본 앨범에는 데뷔곡 ‘몰라요’부터 그해 여름의 ‘Remember’까지 일본어로 담겼어요.",
        "The first Japanese album revisits songs from the debut single through that summer’s Remember.",
    ),
    "2015-09-24": (
        "普美為尹賢尚的單曲獻聲。",
        "보미가 윤현상의 싱글에 피처링했어요.",
        "Bomi featured on this single by Yoon Hyun-sang.",
    ),
    "2015-10-21": (
        "普美和南珠在《Sugar Man》重新演繹了〈잊었니〉。",
        "보미와 남주가 ‘슈가맨’에서 ‘잊었니’를 새롭게 불렀어요.",
        "Bomi and Namjoo revisited 잊었니 on Sugar Man.",
    ),
    "2015-10-28": (
        "南珠為 Damiano 的〈Sweet Now〉獻聲。",
        "남주가 다미아노의 ‘Sweet Now’에 피처링했어요.",
        "Namjoo featured on Damiano’s Sweet Now.",
    ),
    "2015-12-09": (
        "〈Sunday Monday〉最早是《Pink Blossom》的開場曲。這裡一併列出日本限定盤加收的曲目。",
        "‘Pink Blossom’의 첫 곡이 일본 싱글로 나왔어요. 한정판 추가 곡도 함께 담았어요.",
        "The opener of Pink Blossom became a Japanese single. The list includes limited-edition extras.",
    ),
    "2016-03-23": (
        "翻到第二首，可以聽見《Snow Pink》裡〈Yeah〉的日語版。",
        "두 번째 트랙은 ‘Snow Pink’에 실린 ‘Yeah’의 일본어 버전이에요.",
        "The second track revisits Yeah from Snow Pink in Japanese.",
    ),
    "2016-04-18": (
        "恩地第一次以個人迷你專輯和大家見面。〈하늘바라기〉還有鋼琴版。",
        "은지의 첫 솔로 미니 앨범에는 ‘하늘바라기’ 피아노 버전도 있어요.",
        "Eunji’s first solo EP includes a piano version of Hopefully Sky.",
    ),
    "2016-04-19": (
        "五週年當天的歌，後來成為《Pink Revolution》的收尾。",
        "5주년 팬송이 정규 3집의 마지막을 장식했어요.",
        "The fifth-anniversary single later closed Pink Revolution.",
    ),
    "2016-05-19": (
        "恩地為韓劇《戲子》演唱的抒情原聲帶。",
        "은지가 드라마 ‘딴따라’를 위해 부른 어쿠스틱 발라드예요.",
        "Eunji sang this acoustic ballad for the drama Entertainer.",
    ),
    "2016-07-20": (
        "普美和南珠加入十一人夏日企劃，這回還有九位歌手一起唱。",
        "보미와 남주가 다른 아홉 명의 가수와 여름 프로젝트에 참여했어요.",
        "Bomi and Namjoo joined nine other singers for this summer project.",
    ),
    "2016-07-21": (
        "恩地和許閣翻唱 UP 的〈海〉，為 Plan A 的夏日企劃揭開序幕。",
        "은지와 허각이 유피의 ‘바다’를 다시 부르며 플랜에이 여름 프로젝트의 문을 열었어요.",
        "Eunji and Huh Gak opened Plan A’s summer project with a new take on UP’s The Sea.",
    ),
    "2016-08-03": (
        "兩首充滿夏日氣息的歌，年底都收進日專《Pink Doll》。",
        "두 여름 노래 모두 그해 말 ‘Pink Doll’에 실렸어요.",
        "Both songs returned on Pink Doll that December.",
    ),
    "2016-08-18": (
        "恩地為饒舌歌手 Hanhae 的夏日單曲獻聲。",
        "은지가 래퍼 한해의 여름 싱글에 피처링했어요.",
        "Eunji featured on rapper Hanhae’s summer single.",
    ),
    "2016-08-28": (
        "普美為韓劇《灰姑娘與四騎士》獨唱。",
        "보미가 드라마 ‘신데렐라와 네 명의 기사’를 위해 솔로로 불렀어요.",
        "Bomi sang this solo for the drama Cinderella and Four Knights.",
    ),
    "2016-09-26": (
        "從〈Only One〉聽到〈The Wave〉，九首歌串起這一年的兩次發行。",
        "‘내가 설렐 수 있게’로 시작해 ‘네가 손짓해주면’으로 끝나는 아홉 곡이에요.",
        "Nine tracks connect the September opener Only One to April’s The Wave.",
    ),
    "2016-11-02": (
        "恩地參與 MC Mong 專輯《U.F.O》中的一首歌。",
        "은지가 MC몽의 앨범 ‘U.F.O’ 수록곡에 피처링했어요.",
        "Eunji featured on a track from MC Mong’s album U.F.O.",
    ),
    "2016-11-06": (
        "恩地與 BEN、TWICE 志效為《人氣歌謠》企劃合唱。",
        "은지가 ‘인기가요’ 프로젝트에서 벤, 트와이스 지효와 함께 불렀어요.",
        "Eunji teamed up with Ben and TWICE’s Jihyo for this Inkigayo project.",
    ),
    "2016-12-15": (
        "這張年末特別專輯以〈별의 별〉為主打，還收錄了〈NoNoNo〉和〈LUV〉的抒情版。第八首〈Heaven〉由普美和南珠合唱，兩人也一起填詞。",
        "타이틀곡 ‘별의 별’과 ‘NoNoNo’, ‘LUV’의 발라드 버전이 실렸어요. 8번 트랙 ‘잃어버린 조각’은 보미와 남주가 함께 작사하고 불렀어요.",
        "Cause You’re My Star leads this year-end gift for fans. NoNoNo and LUV return as ballads. Bomi and Namjoo wrote the lyrics for their duet Heaven on track eight.",
    ),
    "2016-12-17": (
        "《Dear》發行兩天後，第三次韓國專場在首爾登場。",
        "‘Dear’ 발매 이틀 뒤 서울에서 세 번째 단독 콘서트가 시작됐어요.",
        "The third Korean concert opened in Seoul two days after Dear came out.",
    ),
    "2016-12-21": (
        "這一週連發兩張專輯。《Dear》之後六天，日本迎來第二張日專。",
        "‘Dear’ 발매 6일 뒤 두 번째 일본 정규 앨범이 나왔어요.",
        "Apink’s second Japanese album arrived six days after Dear.",
    ),
    "2017-02-25": (
        "恩地為韓劇《大力女都奉順》演唱第一首原聲帶。",
        "은지가 드라마 ‘힘쎈여자 도봉순’의 첫 번째 OST를 불렀어요.",
        "Eunji sang the first soundtrack release for Strong Girl Bong-soon.",
    ),
    "2017-03-29": (
        "〈Bye Bye〉與〈ぱぴぷぺPON!〉在《Pink Stories》裡分別排第二和第五。",
        "두 곡은 ‘Pink Stories’에서 각각 2번과 5번 트랙이에요.",
        "Look for the two songs at tracks two and five on Pink Stories.",
    ),
    "2017-04-10": (
        "〈너란 봄〉有兩種聽法，開頭有河琳參與，最後則是鋼琴版。",
        "하림이 참여한 ‘너란 봄’과 피아노 버전이 처음과 끝에 있어요.",
        "The Spring opens with Hareem and returns in a piano version at the end.",
    ),
    "2017-04-19": (
        "六週年這天，除了〈Always〉的 MV，成員還為 Pink Panda 準備了手寫信。",
        "데뷔 6주년을 기념해 ‘Always’ 뮤직비디오와 함께 판다를 위한 멤버들의 손 편지도 공개했어요.",
        "For their sixth anniversary, the members shared handwritten letters to Pink Panda alongside the music video.",
    ),
    "2017-06-26": (
        "第六張迷你專輯用〈FIVE〉開場，最後再以它的伴奏結尾。",
        "미니 6집은 ‘FIVE’로 시작해 같은 곡의 반주로 끝나요.",
        "FIVE opens the sixth EP, and its instrumental closes it.",
    ),
    "2017-07-25": (
        "第八張日語單曲與〈I’m in Love〉一起發行。",
        "여덟 번째 일본 싱글의 두 번째 곡은 ‘I’m in Love’예요.",
        "I’m in Love is the companion song on the eighth Japanese single.",
    ),
    "2017-08-03": (
        "Apink、許閣與 VICTON 一起翻唱了 Brown Eyed Girls 的〈Oasis〉。",
        "허각, 에이핑크, 빅톤이 브라운아이드걸스의 ‘오아시스’를 다시 불렀어요.",
        "Huh Gak, Apink and VICTON revisited Oasis by Brown Eyed Girls.",
    ),
    "2017-08-14": (
        "普美與南珠為校園劇《學校 2017》合唱。",
        "보미와 남주가 드라마 ‘학교 2017’을 위해 함께 불렀어요.",
        "Bomi and Namjoo teamed up for the school drama School 2017.",
    ),
    "2017-09-09": (
        "恩地獨唱的企劃單曲，另收錄伴奏。",
        "은지가 솔로로 부른 프로젝트 싱글이에요. 반주 버전도 담겼어요.",
        "A project single sung by Eunji, with an instrumental version included.",
    ),
    "2017-11-08": (
        "第九張日語單曲以星座命名，另一首歌則叫〈Rainbow〉。",
        "별자리 이름을 딴 아홉 번째 일본 싱글에 ‘Rainbow’도 담겼어요.",
        "The ninth Japanese single pairs a constellation with a rainbow.",
    ),
    "2017-12-27": (
        "這張日專把同年的三首單曲〈Bye Bye〉、〈もっとGO!GO!〉與〈Orion〉收在一起。",
        "그해 일본 싱글 ‘Bye Bye’, ‘もっとGO!GO!’, ‘Orion’을 한 장에서 만날 수 있어요.",
        "This Japanese album gathers the year’s three singles, Bye Bye, もっとGO!GO! and Orion.",
    ),
    "2018-01-12": (
        "第四次韓國專場，1 月 12、13 日在首爾連唱兩天。",
        "1월 12일과 13일 서울에서 네 번째 단독 콘서트를 열었어요.",
        "The fourth Korean concert ran on January 12 and 13 in Seoul.",
    ),
    "2018-04-18": (
        "從〈NoNoNo〉到〈Orion〉，九張日語單曲的主打歌都在這裡。",
        "‘NoNoNo’부터 ‘Orion’까지 일본 싱글 아홉 장의 타이틀곡을 모았어요.",
        "All nine Japanese single titles are here, from NoNoNo to Orion.",
    ),
    "2018-04-19": (
        "前一天日本剛發行單曲精選。七週年這天，韓國又迎來新的粉絲歌。",
        "일본 싱글 모음집이 나온 다음 날, 데뷔 7주년 팬송을 공개했어요.",
        "This seventh-anniversary song arrived one day after Japan’s singles collection.",
    ),
    "2018-05-02": (
        "恩地為韓劇《金裝律師》獻唱。",
        "은지가 드라마 ‘슈츠’의 OST를 불렀어요.",
        "Eunji sang this song for the Korean drama Suits.",
    ),
    "2018-07-02": (
        "〈1도 없어〉的英文歌名是〈I’m So Sick〉。找第七張迷你專輯的第一首就能找到它。",
        "미니 7집 첫 곡 ‘1도 없어’의 영어 제목은 ‘I’m So Sick’이에요.",
        "The opener of the seventh EP has two names, 1도 없어 and I’m So Sick.",
    ),
    "2018-07-20": (
        "普美為嘻哈雙人組 Mighty Mouth 的單曲獻聲。",
        "보미가 힙합 듀오 마이티마우스의 싱글에 피처링했어요.",
        "Bomi featured on this single by hip-hop duo Mighty Mouth.",
    ),
    "2018-10-17": (
        "恩地的第三張迷你專輯以〈별 반짝이는 꽃을 위해〉開場，最後唱到〈새벽〉。",
        "은지의 세 번째 미니 앨범은 ‘별 반짝이는 꽃을 위해’에서 ‘새벽’까지 이어져요.",
        "Eunji’s third EP travels from For Hyehwa to 새벽, or dawn.",
    ),
    "2018-11-05": (
        "繼《學校 2017》之後，普美和南珠又為《最完美的離婚》獻聲。",
        "‘학교 2017’에 이어 보미와 남주가 ‘최고의 이혼’ OST도 불렀어요.",
        "After School 2017, the duo returned to drama soundtracks with Matrimonial Chaos.",
    ),
    "2019-01-05": (
        "第五次韓國專場在首爾舉行。兩天演出結束後，隔天就是《Percent》發行日。",
        "서울에서 열린 다섯 번째 단독 콘서트가 끝난 다음 날 ‘PERCENT’가 나왔어요.",
        "Percent came out the day after the two-night fifth Korean concert in Seoul.",
    ),
    "2019-01-07": (
        "《Percent》的第一首用了兩個百分號，歌名念作「응응」。",
        "앨범 제목은 ‘PERCENT’, 첫 곡의 ‘%%’는 ‘응응’이라고 읽어요.",
        "The album is called Percent. Read the two percent signs in the opening track as Eung Eung.",
    ),
    "2019-02-14": (
        "這首 BnN 的戲劇歌曲選在情人節發行。",
        "보미와 남주의 드라마 OST가 밸런타인데이에 나왔어요.",
        "This BnN soundtrack single arrived on Valentine’s Day.",
    ),
    "2019-04-19": (
        "八週年先以單曲與大家見面，隔年又成為《LOOK》的最後一首。",
        "8주년 싱글은 이듬해 ‘LOOK’의 마지막 트랙으로도 실렸어요.",
        "The eighth-anniversary single returned as the final track on LOOK a year later.",
    ),
    "2019-04-30": (
        "這回陪恩地一起唱的是 10cm。",
        "이번에는 은지와 10cm가 함께 걸어요.",
        "Eunji shares this duet with 10cm.",
    ),
    "2019-08-12": (
        "南珠為韓劇《聽見你的歌》演唱第一首原聲帶，PULLIK 共同參與。",
        "남주가 드라마 ‘너의 노래를 들려줘’의 첫 번째 OST를 불렀고 풀릭이 피처링했어요.",
        "Namjoo sang the first soundtrack release for I Wanna Hear Your Song, featuring PULLIK.",
    ),
    "2019-08-21": (
        "夏榮在首張個人迷你專輯裡和 Babylon 合唱，第三首則邀來 Kanto。",
        "하영의 첫 솔로 미니 앨범에 베이빌론과 칸토가 참여했어요.",
        "Hayoung’s solo debut features Babylon on track two and Kanto on track three.",
    ),
    "2019-09-22": (
        "Apink 和池錫辰、李光洙組隊，為《Running Man》粉絲見面會帶來〈PARTY〉。",
        "에이핑크는 지석진, 이광수와 핑코빛을 결성해 ‘런닝맨’ 팬미팅에서 ‘PARTY’를 선보였어요.",
        "Apink teamed up with Ji Suk-jin and Lee Kwang-soo for the Running Man fan meeting.",
    ),
    "2019-10-07": (
        "恩地與 dpole、鮮于貞娥、劉勝宇、劉在煥為音樂節目《Sound of Music》合作。",
        "은지가 ‘사운드 오브 뮤직 - 음악의 탄생’에서 디폴, 선우정아, 유승우, 유재환과 함께 불렀어요.",
        "Eunji joined Dpole, Sunwoo Jung-a, Yu Seung-woo and Yoo Jae-hwan for the music show Sound of Music.",
    ),
    "2019-10-14": (
        "《Sound of Music》的第二首合作曲，恩地與同一組音樂人再度合唱。",
        "‘사운드 오브 뮤직’의 두 번째 곡으로, 은지가 같은 음악가들과 다시 함께했어요.",
        "The second release from Sound of Music reunited Eunji with the same group of musicians.",
    ),
    "2019-10-31": (
        "恩地與許閣再次對唱，推出這首離別情歌。",
        "은지와 허각이 이별 노래로 다시 듀엣을 선보였어요.",
        "Eunji and Huh Gak reunited for this breakup duet.",
    ),
    "2020-02-01": (
        "第六次韓國專場，2 月 1、2 日回到首爾奧林匹克公園。",
        "여섯 번째 단독 콘서트로 2월 1일과 2일 올림픽공원을 다시 찾았어요.",
        "The group returned to Olympic Park on February 1 and 2 for their sixth Korean concert.",
    ),
    "2020-03-07": (
        "恩地在《Sugar Man 3》重新詮釋這首歌，收錄於第 13 集音源。",
        "은지가 ‘슈가맨3’에서 다시 부른 노래로, 13회 음원에 실렸어요.",
        "Eunji’s remake for Sugar Man 3 appears on the episode 13 release.",
    ),
    "2020-04-13": (
        "Moment · 初瓏把成員想對歌迷說的話寫進歌詞。九週年特別影片裡，有一隻粉紅熊貓陪著女孩走過森林。",
        "Moment · 초롱이 팬들에게 보내는 편지처럼 가사를 썼어요. 9주년 특별 영상에는 소녀와 함께 숲을 걷는 분홍 판다가 나와요.",
        "Moment · Chorong wrote the lyrics as a letter to fans. In the ninth-anniversary video, a pink panda walks through the forest with a girl.",
    ),
    "2020-04-19": (
        "《LOOK》發行六天後，Apink 公開〈Moment〉的九週年特別影片。",
        "‘LOOK’ 발매 엿새 뒤 ‘너의 모든 순간을 사랑해’ 9주년 영상을 공개했어요.",
        "The ninth-anniversary video for Moment appeared six days after LOOK.",
    ),
    "2020-05-07": (
        "夏榮為韓劇《靈魂修善工》演唱第一首原聲帶。",
        "하영이 드라마 ‘영혼수선공’의 첫 번째 OST를 불렀어요.",
        "Hayoung sang the first soundtrack release for the drama Soul Mechanic.",
    ),
    "2020-07-15": (
        "恩地的第四張迷你專輯把〈AWay〉排在〈Simple is the best〉之後。",
        "은지의 미니 4집에서 ‘Simple is the best’ 다음으로 ‘AWay’가 이어져요.",
        "AWay follows Simple is the best on Eunji’s fourth EP.",
    ),
    "2020-07-31": (
        "南珠與 NIEL、南道賢為 Cool Summer Project 合唱〈命運〉。",
        "남주가 쿨 썸머 프로젝트에서 니엘, 남도현과 ‘운명’을 불렀어요.",
        "Namjoo sang Destiny with NIEL and Nam Do-hyon for the Cool Summer Project.",
    ),
    "2020-08-14": (
        "南珠再度參與 Cool Summer Project，這次與 RAVI、姜勝植合唱。",
        "남주가 쿨 썸머 프로젝트에서 이번엔 라비, 강승식과 함께 불렀어요.",
        "Namjoo returned to the Cool Summer Project, this time with RAVI and Kang Seung-sik.",
    ),
    "2020-09-01": (
        "夏榮與 JeA、CHEETAH、徐恩光、朴宰正合唱。",
        "하영이 제아, 치타, 서은광, 박재정과 함께 불렀어요.",
        "Hayoung sang this collaboration with JeA, Cheetah, Seo Eun-kwang and Parc Jae-jung.",
    ),
    "2020-09-07": (
        "南珠首張個人單曲專輯收錄〈Bird〉與它的伴奏。",
        "남주의 첫 솔로 싱글 앨범에는 ‘Bird’와 반주가 담겼어요.",
        "Namjoo’s first solo single album pairs Bird with its instrumental.",
    ),
    "2020-09-27": (
        "恩地為《취향저격 그녀》原聲帶獻唱。",
        "은지가 ‘취향저격 그녀’의 OST를 불렀어요.",
        "Eunji sang this song for the She Is My Type soundtrack.",
    ),
    "2020-12-05": (
        "恩地為韓劇《Start-Up：我的新創時代》獻唱。",
        "은지가 드라마 ‘스타트업’의 OST를 불렀어요.",
        "Eunji sang this song for the drama Start-Up.",
    ),
    "2021-03-05": (
        "相隔九年，恩地與梁耀燮為網漫《乖乖女的戀愛指南》重新錄製了〈Love Day〉。",
        "9년 만에 은지와 양요섭이 웹툰 ‘바른연애 길잡이’를 위해 ‘LOVE DAY’를 다시 불렀어요.",
        "Nine years later, Eunji and Yang Yoseop revisited Love Day for the webtoon Romance 101.",
    ),
    "2021-04-19": (
        "普美參與了這首十週年粉絲歌的作詞，把對歌迷的感謝寫進一首中板舞曲。",
        "보미가 데뷔 10주년 팬송 작사에 참여했어요. 팬들에게 전하는 고마움을 미디엄 템포 댄스곡에 담았어요.",
        "Bomi helped write the lyrics for this mid-tempo dance track thanking fans on Apink’s tenth anniversary.",
    ),
    "2021-06-10": (
        "南珠為《시간의 계단》演唱第二首原聲帶。",
        "남주가 ‘시간의 계단’의 두 번째 OST를 불렀어요.",
        "Namjoo sang the second release from The Stairway of Time soundtrack.",
    ),
    "2021-07-20": (
        "夏榮為《연애시발.(점)》演唱〈Couple〉。恩地在 2025 年也與徐仁國推出同名歌曲。",
        "하영이 ‘연애시발.(점)’의 OST로 ‘커플’을 불렀어요. 2025년에는 은지와 서인국도 같은 제목의 노래를 발표했어요.",
        "Hayoung sang Couple for the Start Dating soundtrack. Eunji and Seo In-guk released a song with the same title in 2025.",
    ),
    "2021-08-16": (
        "普美為禹太雲與 I-ONE 的單曲獻聲。",
        "보미가 우태운과 아이원의 싱글에 피처링했어요.",
        "Bomi featured on this single by Woo Tae-woon and I-ONE.",
    ),
    "2021-09-03": (
        "夏榮與 Sarang 合作的清爽單曲。",
        "하영과 Sarang이 함께한 청량한 프로젝트 싱글이에요.",
        "Hayoung and Sarang teamed up for this refreshing project single.",
    ),
    "2021-10-29": (
        "恩地主演《酒鬼都市女人們》，也親自為這部劇獻唱。",
        "은지가 주연한 드라마 ‘술꾼도시여자들’의 OST를 직접 불렀어요.",
        "Eunji starred in Work Later, Drink Now and also sang for its soundtrack.",
    ),
    "2021-12-31": (
        "Apink 以一場歌迷見面會為出道十週年收尾。",
        "데뷔 10주년의 마지막 날을 팬미팅으로 마무리했어요.",
        "A fan meeting closed the group’s tenth anniversary year.",
    ),
    "2022-02-14": (
        "〈Dilemma〉開場，十週年的〈Thank You〉收尾。中間還有兩組三人分隊的〈Nothing〉和〈Red Carpet〉。",
        "‘Dilemma’로 시작해 ‘고마워’로 끝나요. 가운데는 두 유닛의 ‘Nothing’과 ‘Red Carpet’이 있어요.",
        "Dilemma opens and Thank You closes. In between are the two trio tracks Nothing and Red Carpet.",
    ),
    "2022-04-08": (
        "孫娜恩宣布離團。初瓏、普美、恩地、南珠、夏榮繼續以 Apink 活動。",
        "손나은이 탈퇴를 알렸어요. 초롱, 보미, 은지, 남주, 하영이 활동을 이어갔어요.",
        "Son Naeun announced her departure. Chorong, Bomi, Eunji, Namjoo and Hayoung continued as Apink.",
    ),
    "2022-04-19": (
        "十一週年歌隔年也收進五人迷你專輯《SELF》。",
        "11주년 팬송은 이듬해 다섯 명이 발표한 ‘SELF’에도 담겼어요.",
        "The eleventh-anniversary song reappears on SELF, the next year’s five-member EP.",
    ),
    "2022-04-30": (
        "音樂劇《太陽之歌》原聲帶收錄南珠與 SHINee 溫流的對唱，以及她的獨唱。這裡列出南珠參與的曲目。",
        "뮤지컬 ‘태양의 노래’ 음반에서 남주가 샤이니 온유와 부른 듀엣과 솔로곡이에요. 남주가 부른 곡만 실었어요.",
        "The Midnight Sun musical soundtrack includes a duet by Namjoo and SHINee’s Onew and a Namjoo solo. Only her tracks are listed here.",
    ),
    "2022-05-20": (
        "在作詞家金伊娜的企劃中，恩地重新詮釋了這首由朴根泰作曲的抒情歌。",
        "작사가 김이나의 프로젝트에서 은지가 박근태 작곡의 이 발라드를 다시 불렀어요.",
        "Eunji revisited this ballad by composer Park Geun-tae for lyricist Kim Eana’s project.",
    ),
    "2022-06-22": (
        "普美與尹尚在《New Festa》合唱〈紫色香氣〉。",
        "보미가 ‘뉴페스타’에서 윤상과 ‘보라빛 향기’를 불렀어요.",
        "Bomi sang Violet Fragrance with Yoon Sang for New Festa.",
    ),
    "2022-07-12": (
        "初瓏與普美組成初普（CHOBOM）。首張單曲專輯除了同名主打，還有〈Oscar〉與〈Feel Something〉。",
        "초롱과 보미의 첫 싱글 앨범에 타이틀곡과 ‘Oscar’, ‘Feel Something’이 실렸어요.",
        "Chorong and Bomi paired their title track with Oscar and Feel Something for their unit debut.",
    ),
    "2022-11-11": (
        "翻唱專輯《log》從一趟找自己的旅程唱到〈三十歲之際〉。",
        "은지의 리메이크 앨범은 ‘나에게로 떠나는 여행’에서 ‘서른 즈음에’로 이어져요.",
        "Eunji’s covers album opens with Journey for Myself and closes with About Thirty.",
    ),
    "2022-11-28": (
        "恩地為《Themselves》原聲帶第一章獻唱。",
        "은지가 ‘Themselves’ OST의 첫 번째 챕터를 불렀어요.",
        "Eunji sang the first chapter of the Themselves soundtrack.",
    ),
    "2022-12-21": (
        "初普為 Refresh 企劃錄製這首歌，回應曹圭滿的〈다줄거야〉。",
        "에이핑크 초봄이 리프레시 프로젝트에서 조규만의 ‘다줄거야’에 답하는 노래를 불렀어요.",
        "For the Refresh project, CHOBOM recorded an answer to Cho Kyu-man’s I Will Give You All.",
    ),
    "2023-04-05": (
        "〈D N D〉打開第十張迷你專輯，第三首〈Me, Myself & I〉則呼應專輯名稱。",
        "‘D N D’로 시작하는 미니 10집에서 세 번째 곡 ‘Me, Myself & I’는 앨범 제목을 떠올리게 해요.",
        "D N D opens the tenth EP. Look for an echo of the album title in track three, Me, Myself & I.",
    ),
    "2023-04-15": (
        "出道十二週年前夕，Apink 在首爾連開兩場粉絲演唱會。",
        "데뷔 12주년을 앞두고 서울에서 이틀간 팬 콘서트를 열었어요.",
        "Apink played two fan concerts in Seoul just before their twelfth anniversary.",
    ),
    "2023-04-19": (
        "十二週年紀念影片選用的是《SELF》的第四首〈Candy〉。",
        "12주년 기념 영상에서 미니 10집의 네 번째 트랙 ‘Candy’를 만날 수 있어요.",
        "The twelfth-anniversary video features Candy, track four on SELF.",
    ),
    "2023-05-16": (
        "恩地與圭賢為電影《여름날 우리》合唱。她曾在 2012 年和徐仁國唱過同名歌曲。",
        "은지와 규현이 영화 ‘여름날 우리’를 위해 함께 불렀어요. 은지는 2012년에 서인국과도 같은 제목의 노래를 불렀어요.",
        "Eunji and Kyuhyun recorded this duet for the film My Love. She also sang a song with the same Korean title with Seo In-guk in 2012.",
    ),
    "2023-12-11": (
        "先有冬季單曲，隔年首爾的演唱會也叫《Pink Christmas》。",
        "겨울 싱글과 이듬해 서울 콘서트가 같은 이름을 썼어요.",
        "The winter single shares its name with the group’s Seoul concert the following December.",
    ),
    "2024-03-18": (
        "南珠的第二張個人單曲專輯以 Daniel Henney 的旁白開場。",
        "남주의 두 번째 싱글 앨범은 다니엘 헤니의 내레이션으로 시작해요.",
        "Daniel Henney narrates the opening track of Namjoo’s second single album.",
    ),
    "2024-04-19": (
        "十三週年的〈Wait Me There〉有個很美的韓文歌名「기억, 그 아름다움」，意思是「回憶，那份美好」。",
        "데뷔 13주년 팬송 ‘기억, 그 아름다움’의 영어 제목은 ‘Wait Me There’예요.",
        "The Korean title of this thirteenth-anniversary song evokes the beauty of a memory.",
    ),
    "2024-07-02": (
        "朴初瓏為 The PLAYlist 企劃錄製了個人單曲〈Fallin'〉，第二軌是伴奏版。",
        "박초롱이 더플리 프로젝트에서 부른 솔로곡이에요. 두 번째 트랙은 반주 버전이에요.",
        "Park Chorong recorded Fallin’ for The PLAYlist. The second track is the instrumental version.",
    ),
    "2024-07-13": (
        "恩地主演《日夜變身女》，也親自為這部劇獻唱。",
        "은지가 주연한 드라마 ‘낮과 밤이 다른 그녀’의 OST를 직접 불렀어요.",
        "Eunji starred in Miss Night and Day and also sang for its soundtrack.",
    ),
    "2024-12-21": (
        "第七次韓國專場，12 月 21、22 日在首爾 KBS Arena 登場。",
        "서울 KBS 아레나에서 12월 21일과 22일 일곱 번째 단독 콘서트를 열었어요.",
        "The seventh Korean concert took place at KBS Arena in Seoul on December 21 and 22.",
    ),
    "2025-02-01": (
        "第七次巡演來到台北國際會議中心，和台灣 Panda 一起過年。",
        "타이베이 국제컨벤션센터에서 대만 판다와 설 연휴를 함께 보냈어요.",
        "The tour celebrated Lunar New Year with Taiwanese Pandas at Taipei International Convention Center.",
    ),
    "2025-03-16": (
        "恩地與徐仁國翻唱水晶男孩的〈Couple〉，隨後也公開〈All For You〉的樂團現場版。",
        "은지와 서인국이 젝스키스의 ‘커플’을 다시 불렀고, 이어 ‘All For You’ 밴드 라이브도 공개했어요.",
        "Eunji and Seo In-guk remade SECHSKIES’ Couple, then shared a live band version of All For You.",
    ),
    "2025-04-19": (
        "十四週年送給歌迷的這首歌，整首歌詞都由南珠寫下。",
        "데뷔 14주년에 팬들에게 선물한 곡으로, 남주가 단독으로 작사했어요.",
        "Namjoo wrote all the lyrics for this gift to fans in Apink’s fourteenth anniversary year.",
    ),
    "2025-07-07": (
        "初瓏、普美、南珠、夏榮簽約新公司，團體活動繼續。",
        "초롱, 보미, 남주, 하영이 위드어스와 계약하고 그룹 활동을 이어갔어요.",
        "Chorong, Bomi, Namjoo and Hayoung signed with With US while continuing group activities.",
    ),
    "2025-08-18": (
        "恩地親自作詞，把這首生日歌當作送給歌迷的禮物。",
        "은지가 팬들에게 선물하고 싶어 직접 가사를 쓴 생일 노래예요.",
        "Eunji wrote the lyrics to this birthday song as a gift for her fans.",
    ),
    "2025-10-15": (
        "南珠與台灣歌手瑪菲司、OTWO 合作的全英文單曲。",
        "남주가 대만 가수 마비스, OTWO와 함께한 영어 싱글이에요.",
        "Namjoo joined Taiwanese singer Mavis and OTWO for this English-language single.",
    ),
    "2026-01-05": (
        "第十一張迷你專輯以〈Love Me More〉開場。五首歌的最後，成員唱著〈손을 잡아줘〉，請你牽起她們的手。",
        "미니 11집은 ‘Love Me More’로 시작해 다섯 번째 곡 ‘손을 잡아줘’로 끝나요.",
        "Love Me More opens the eleventh EP. The fifth and final title, 손을 잡아줘, means “hold my hand”.",
    ),
    "2026-01-15": (
        "相隔十四年，Apink 在當年〈MY MY〉初次奪冠的節目再度拿下第一。",
        "‘MY MY’로 첫 1위를 했던 무대에서 14년 뒤 ‘Love Me More’로 다시 1위를 했어요.",
        "Fourteen years after MY MY, Apink won again on the same show with Love Me More.",
    ),
    "2026-02-03": (
        "恩地翻唱〈鸚鵡〉，原曲曾收錄在韓劇《宮》的原聲帶。",
        "드라마 ‘궁’의 OST로 사랑받은 ‘앵무새’를 은지가 다시 불렀어요.",
        "Eunji recorded a new version of Parrot, originally heard on the soundtrack of Princess Hours.",
    ),
    "2026-02-21": (
        "出道十五週年巡演從首爾出發，兩場的歌單還有不同。",
        "15주년 투어의 출발지 서울에서 이틀간 서로 다른 세트리스트를 선보였어요.",
        "The anniversary tour opened with different set lists across two nights in Seoul.",
    ),
    "2026-03-07": (
        "台北站在台北國際會議中心舉行。恩地開玩笑請大家多帶朋友來，希望下次能唱進台北大巨蛋。",
        "타이베이 국제컨벤션센터에서 은지는 다음엔 타이베이 돔에서 만나자며 친구들도 데려오라고 농담했어요.",
        "At Taipei International Convention Center, Eunji joked about bringing enough friends to fill Taipei Dome next time.",
    ),
    "2026-03-21": (
        "澳門站在百老匯舞台連唱兩天，分別是 3 月 21、22 日。",
        "마카오 브로드웨이 극장에서 3월 21일과 22일 두 차례 공연했어요.",
        "Apink played Broadway Theatre in Macau on March 21 and 22.",
    ),
    "2026-04-04": (
        "四月第一站來到新加坡的 Arena @ EXPO。",
        "4월 첫 공연은 싱가포르 Arena @ EXPO에서 열렸어요.",
        "Singapore’s Arena @ EXPO hosted the first April stop.",
    ),
    "2026-04-11": (
        "距離出道十五週年還有八天，Apink 在高雄與 Panda 相見。",
        "데뷔 15주년을 여드레 앞두고 가오슝에서 판다를 만났어요.",
        "Apink met Pandas in Kaohsiung eight days before their fifteenth anniversary.",
    ),
    "2026-04-19": (
        "十五週年的 4 月 19 日，Apink 用一首流行搖滾粉絲歌，回望與 Pink Panda 一起走過的四季。",
        "데뷔 15주년인 4월 19일, 판다와 함께 보낸 사계절을 돌아보는 팝 록 팬송을 발표했어요.",
        "On April 19, Apink marked fifteen years with a pop rock song about the seasons they’ve shared with Pink Panda.",
    ),
    "2026-04-20": (
        "香港站的第一場正好落在 4 月 19 日出道紀念日，隔天又加演一場。",
        "홍콩에서 데뷔 기념일인 4월 19일에 이어 20일에도 추가 공연을 열었어요.",
        "The Hong Kong show fell on Apink’s April 19 anniversary. An extra performance followed on April 20.",
    ),
    "2026-05-03": (
        "馬尼拉最終場前一週，Apink 登上吉隆坡 Mega Star Arena。",
        "마닐라 마지막 공연 일주일 전 쿠알라룸푸르 메가 스타 아레나에 올랐어요.",
        "Apink played Mega Star Arena in Kuala Lumpur one week before the Manila finale.",
    ),
    "2026-05-10": (
        "從首爾、台北、澳門、新加坡、高雄、香港、吉隆坡到馬尼拉，八城巡演在菲律賓落幕。",
        "서울, 타이베이, 마카오, 싱가포르, 가오슝, 홍콩, 쿠알라룸푸르를 거쳐 마닐라에서 투어를 마쳤어요.",
        "After Seoul, Taipei, Macau, Singapore, Kaohsiung, Hong Kong and Kuala Lumpur, the tour closed in Manila.",
    ),
    "2026-07-08": (
        "恩地為李信赫的單曲獻聲。",
        "은지가 이신혁의 싱글에 피처링했어요.",
        "Eunji featured on this single by Lee Shin-hyuk.",
    ),
    "2026-08-11": (
        "恩地的第五張個人迷你專輯從〈파도〉開始，一共七首。",
        "은지의 다섯 번째 솔로 미니 앨범은 ‘파도’로 시작하는 일곱 곡이에요.",
        "Eunji’s fifth solo EP opens with 파도 (i love LOVE), the first of seven tracks.",
    ),
    "2026-11-14": (
        "恩地的四城個人巡演在台北收官。11 月公布的首爾安可場預定在 12 月 30、31 日舉行。",
        "은지가 타이베이에서 네 도시 투어를 마쳤어요. 서울 앙코르 공연은 12월 30일과 31일로 예고됐어요.",
        "Eunji closed her four-city solo tour in Taipei. Seoul encores were announced for December 30 and 31.",
    ),
    "2026-12-01": (
        "初瓏、普美、南珠、夏榮與輝人、HUI 合唱這張聖誕合輯的主打歌。第二首〈Christmas Candlelight〉由四位 Apink 成員演唱。",
        "초롱, 보미, 남주, 하영이 휘인, 후이와 크리스마스 앨범의 타이틀곡을 불렀어요. 두 번째 곡 ‘Christmas Candlelight’는 에이핑크 네 멤버가 함께 불렀어요.",
        "Chorong, Bomi, Namjoo and Hayoung join Whee In and HUI on the Christmas album’s title track. The four Apink members sing Christmas Candlelight together.",
    ),
    "2026-12-05": (
        "恩地在《玩什麼好呢？》的’95 首爾歌謠祭盲選中，演唱申成宇的〈序詩〉。",
        "은지가 ‘놀면 뭐하니?’ ’95 서울가요제 블라인드 오디션에서 신성우의 ‘서시’를 불렀어요.",
        "Eunji sang Shin Sung-woo’s song in the blind audition for Hangout with Yoo’s ’95 Seoul song festival.",
    ),
    "2026-12-12": (
        "恩地在’95 首爾歌謠祭決賽舞台上，重新演唱朴美京的舞曲。",
        "은지가 ’95 서울가요제 본선에서 박미경의 댄스곡을 다시 불렀어요.",
        "Eunji performed Park Mi-kyung’s dance song in the final of the ’95 Seoul song festival.",
    ),
    "2026-12-15": (
        "官方公開下半年大學校慶的幕後花絮，從舞台側面回顧這一季。",
        "공식 채널에서 하반기 대학 축제 무대 뒤 이야기를 공개했어요.",
        "The group shared a behind-the-scenes look at the second half of the year’s university festival season.",
    ),
}

# Keep same-day releases independent in the list, search index and detail pane.
_TIMELINE = sorted(
    [(r.date, r) for r in RELEASES] + [(day, None) for day in _EVENTS],
    key=lambda row: row[0],
)
DATES = [day for day, _ in _TIMELINE]
ITEMS = tuple(item for _, item in _TIMELINE)

# The Tk panel and the standalone timeline use the same localized filters.
TOPICS = {
    "": {"zh_TW": "全部主題", "ko": "모든 주제", "en": "All topics"},
    "419": {"zh_TW": "4.19 粉絲頌與週年", "ko": "4.19 팬송과 기념일", "en": "4.19 Anniversaries"},
    "Eunji": {"zh_TW": "恩地作品與合作", "ko": "은지 솔로·협업", "en": "Eunji songs"},
    "Bomi": {"zh_TW": "普美作品與合作", "ko": "보미 솔로·협업", "en": "Bomi songs"},
    "Chorong": {"zh_TW": "初瓏作品與合作", "ko": "초롱 솔로·협업", "en": "Chorong songs"},
    "Namjoo": {"zh_TW": "南珠作品與合作", "ko": "남주 솔로·협업", "en": "Namjoo songs"},
    "Hayoung": {"zh_TW": "夏榮作品與合作", "ko": "하영 솔로·협업", "en": "Hayoung songs"},
    "CHOBOM": {"zh_TW": "初普作品", "ko": "초봄 음반", "en": "CHOBOM"},
    "BnN": {"zh_TW": "BnN 普美與南珠", "ko": "BnN 보미·남주", "en": "Apink BnN"},
    "apink_albums": {"zh_TW": "Apink 團體專輯", "ko": "에이핑크 단체 음반", "en": "Apink albums"},
}


_UNITS = {"CHOBOM": ("Chorong", "Bomi"), "BnN": ("Bomi", "Namjoo")}


def _topics(day, item):
    topics = []
    if day.endswith("-04-19") and day > "2011-04-19":
        topics.append("419")
    if item and item.is_apink_album:
        topics.append("apink_albums")
    elif item:
        # A member's list holds everything they sang outside the group: solo work,
        # sub-units, soundtracks and collaborations.
        singers = item.members or _UNITS.get(item.credit, ())
        topics.extend(key for key in dict.fromkeys((item.credit, *singers)) if key in TOPICS)
    return tuple(topics)


ITEM_TOPICS = tuple(_topics(*row) for row in _TIMELINE)
# The standalone exporter still consumes one primary topic per entry.
TOPIC_IDS = tuple(topics[0] if topics else "" for topics in ITEM_TOPICS)


def _entry(date, release):
    title = release.title if release else _EVENTS[date]
    sources = release.sources if release else ()
    key = release.story_key if release and release.story_key else date
    if key in _REFERENCES:
        sources += (_REFERENCES[key],)
    return int(date[:4]), title, dict(zip(_LANGS, _STORIES[key], strict=True)), *sources


SONGS = tuple(_entry(day, item) for day, item in _TIMELINE)


# Editorial glosses for Korean titles. Preserve the catalogue string verbatim,
# including alternate titles, featured artists, versions and instrumental flags.
_ZH_TW = {
    "몰라요": "我不知道", "우리 그냥 사랑하게 해주세요": "就讓我們相愛吧", "꿈결처럼": "宛如夢境",
    "4월 19일": "4月19日", "고양이": "貓咪", "하늘 높이": "高高飛上天空",
    "우리 사랑 이대로": "就這樣相愛", "일년전에": "一年前", "짧은머리": "短髮",
    "난 니가 필요해": "我需要你", "크리스마스 노래": "聖誕歌", "미니": "迷你",
    "사랑동화": "愛情童話", "마이달링": "我的寶貝", "이제 그만 싸우자": "別再吵了",
    "천사가 아냐": "我不是天使", "동화 같은 사랑": "童話般的愛情", "새끼손가락": "小指",
    "사진": "照片", "끌려": "被你吸引", "꽃잎점": "花瓣占卜", "신기하죠": "很神奇吧",
    "잊었니": "你忘了嗎", "하늘바라기": "仰望天空", "사랑은 바람처럼": "愛如風",
    "사랑이란": "所謂的愛", "네가 손짓해주면": "如果你向我招手",
    "우리의 밤은 당신의 낮보다 아름답다": "我們的夜晚比你的白天更美", "바다": "大海",
    "내가 설렐 수 있게": "讓我心動", "별의 별": "星中之星", "흔한 일": "平凡的事",
    "잃어버린 조각": "遺失的拼圖", "그 봄날, 이 가을": "那年春天，這個秋天",
    "너란 봄": "名為你的春天", "처음 느껴본 이별": "初次體會的離別",
    "소녀의 소년": "少女的少年", "서울의 달": "首爾的月亮", "콕콕": "戳戳",
    "좋아요!": "喜歡！", "오아시스": "綠洲", "기적 같은 이야기": "奇蹟般的故事",
    "1도 없어": "一點都沒有", "별 그리고..": "星星，還有……", "말보다 너": "比起言語，更想要你",
    "별 반짝이는 꽃을 위해": "獻給閃著星光的花", "어떤가요": "你好嗎",
    "계절이 바뀌듯": "就像季節更迭", "상자": "盒子", "신경 쓰여요": "我很在意",
    "김비서": "金秘書", "새벽": "凌晨", "좋겠다": "那該有多好", "%%": "嗯嗯",
    "안아줘요": "抱抱我", "느낌적인 느낌": "那種感覺", "줄다리기": "拔河",
    "기억 더하기": "記憶相加", "이상해": "好奇怪", "같이 걸어요": "一起走吧",
    "덤더럼": "若無其事", "너의 모든 순간을 사랑해": "我愛你的每一刻",
    "후": "呼", "두고 왔나 봐요": "好像忘了帶走", "보습의 중요성": "保濕的重要性",
    "느리게 가는 세상": "慢慢走的世界", "고마워": "謝謝你", "그날의 봄": "那天的春天",
    "작은 별": "小星星", "나만 알면 돼": "只要我知道就好", "그 중에 그대를 만나": "在茫茫人海中遇見你",
    "나에게로 떠나는 여행": "尋找自己的旅行", "흰수염고래": "藍鯨", "꿈": "夢",
    "사랑을 위하여": "為了愛", "서른 즈음에": "三十歲左右", "난 너로 채워진다": "我的世界充滿了你",
    "Wait Me There": "回憶，那份美好", "모르시나요": "你不知道嗎", "커플": "情侶",
    "나오늘생일이다?": "今天是我的生日耶？", "손을 잡아줘": "請牽起我的手", "앵무새": "鸚鵡",
    "파도": "海浪", "링귀니": "義大利扁麵", "바람따라": "隨風", "다시 못 만날 것 같아": "好像再也見不到你",
    "낭만파티": "浪漫派對", "사랑이 지나간 자리": "愛走過的地方", "크리스마스 레시피": "聖誕食譜",
    "헤어질걸 알기에": "因為知道會分手", "너부터 잘 해": "先管好你自己", "그대라구요": "就是你啊",
    "알아 알아": "我知道，我知道", "Lovely해": "好可愛", "밥 한 끼 해요": "一起吃頓飯吧",
    "사랑 앞에서": "在愛情面前", "여름, 아이스크림": "夏天，冰淇淋", "널 너무 사랑해서": "因為太愛你",
    "내가 예뻐진 이유": "我變漂亮的理由", "그대란 정원": "名為你的庭園", "달다 지금": "現在好甜",
    "마니또": "秘密好友", "바람 불면": "起風時", "예쁜 여자": "漂亮的女人",
    "빵빵": "叭叭", "이별은 늘 그렇게": "離別總是如此", "너에게 난 나에게 넌": "我之於你，你之於我",
    "운명": "命運", "그 여름": "那年夏天", "너의 밤은 어때": "你的夜晚如何",
    "혼잣말": "自言自語", "끝에, 우리": "最後，我們", "백신": "疫苗",
    "인생 한잔": "人生一杯", "너라는 멜로디": "名為你的旋律", "그런 날이 오게 될까?": "那樣的日子會來嗎",
    "보라빛 향기": "紫色香氣", "첫 눈에 멜로디": "一見傾心的旋律", "소풍과 안부": "郊遊與問候",
    "서시": "序詩", "넌 그렇게 살지 마": "你別那樣活",
}


def _translation(track):
    title = track.partition("(")[0].strip()
    return _ZH_TW.get(title, "") if any("가" <= c <= "힣" for c in track) else ""


def track_title(track: str, lang: str) -> str:
    """Format one raw Release.tracks entry for the requested locale."""
    if lang == "zh_TW" and (translation := _translation(track)):
        return f"{track}（{translation}）"
    return track


_MEMBERS = {
    "Chorong": ("朴初瓏", "박초롱", "Chorong"), "Bomi": ("尹普美", "윤보미", "Bomi"),
    "Eunji": ("鄭恩地", "정은지", "Eunji"), "Namjoo": ("金南珠", "김남주", "Namjoo"),
    "Hayoung": ("吳夏榮", "오하영", "Hayoung"), "Naeun": ("孫娜恩", "손나은", "Naeun"),
}


def credit_labels(credits: MemberCredits, lang: str) -> tuple[str, ...]:
    """One short label per member and role, for a track or a release."""
    i = _LANGS.index(lang) if lang in _LANGS else 2
    roles = (("作詞", "작사", "Lyrics"), ("作曲", "작곡", "Music"))
    return tuple(f"{_MEMBERS[member][i]} · {role[i]}"
                 for members, role in zip(credits, roles, strict=True) for member in members)


def _key(text):
    # Strip accents, then recompose Hangul so 미니 does not match 포미닛.
    folded = "".join(c for c in normalize("NFKD", text.casefold()) if c.isalnum() or c == "%")
    return normalize("NFC", folded)


def _keywords(date, release, entry, topics):
    fields = [date, entry[1], *entry[2].values()]
    for topic in topics:
        fields.extend(TOPICS[topic].values())
    if "419" in topics or date in ("2014-01-13", "2016-12-15"):
        fields.extend(("粉絲頌", "飯頌", "粉絲歌", "팬송", "fan song"))
    if date == "2014-01-13":
        fields.extend(("千日", "1000日", "千日粉絲頌"))
    if "christmas" in entry[1].casefold():
        fields.extend(("聖誕", "크리스마스"))
    if release and release.credit == "Eunji" and date not in (
            "2019-04-30", "2022-05-20", "2025-03-16", "2025-08-18", "2026-02-03"):  # singles
        fields.extend(("恩地個人專輯", "은지 솔로 앨범", "Eunji albums"))
    if release:
        fields.append(release.credit)
        # The formatted title contains the complete raw track and the gloss.
        fields.extend(track_title(track, "zh_TW") for track in release.tracks)
        credits = release.member_credits
        for lang in _LANGS:
            fields.extend(credit_labels(credits, lang))
        if date in ("2014-11-24", "2016-07-20", "2016-12-15"):
            fields.append("BnN")  # CD bonus, Summer 11 collaboration and Heaven duet
        if date == "2015-10-21":
            fields.extend(("2015 잊었니", "Have You Forgotten"))
        fields.extend({
            "Eunji": ("恩地", "정은지", "은지"), "Namjoo": ("南珠", "김남주", "남주"),
            "Hayoung": ("夏榮", "오하영", "하영"), "Chorong": ("初瓏", "박초롱", "초롱"),
            "CHOBOM": ("Chorong", "Bomi", "初瓏", "普美", "初普組合", "초봄", "윤보미", "박초롱"),
            "BnN": ("Namjoo", "Bomi", "南珠", "普美", "김남주", "윤보미", "비앤엔", "에이핑크 BnN"),
        }.get(release.credit, ()))
        for member in release.members:
            fields.extend(_MEMBERS[member])
    # Index full Chinese names wherever a member is mentioned, including collaborations.
    for name, _, _ in _MEMBERS.values():
        if any(name[1:] in field for field in fields):
            fields.append(name)
    return " ".join(map(_key, fields))


_INDEX = tuple(_keywords(day, item, entry, topics)
               for (day, item), entry, topics in zip(_TIMELINE, SONGS, ITEM_TOPICS, strict=True))


def matching(year="", query="", topic=""):
    term = _key(query)
    return [i for i, date in enumerate(DATES)
            if (not topic or topic in ITEM_TOPICS[i])
            and date.startswith(year) and term in _INDEX[i]]
