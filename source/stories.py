"""点击剧情与个人配图索引。每句的图片前缀标识发言角色。"""
import random
from extra_art import EXTRA_HASHES

REVISION = '70db472a885653687dbd3935cbf82801d83154b8'
STORIES = [
  [
    [
      "yier-milktea.gif",
      "布布，你喝哪杯？"
    ],
    [
      "bubu-bottle.gif",
      "你先挑。诶，这两杯怎么都插了吸管？"
    ],
    [
      "yier-bottle.gif",
      "这杯太甜，那杯刚好。都替你尝过了。"
    ],
    [
      "bubu-crown.gif",
      "行，试喝官。太甜那杯归我。"
    ]
  ],
  [
    [
      "yier-read.webp",
      "你翻得这么快，看得进去嘛？"
    ],
    [
      "bubu-read.webp",
      "我在找刚才那页，画了半个西瓜的。"
    ],
    [
      "yier-book.gif",
      "别找啦，你看我这页。"
    ],
    [
      "bubu-melon.webp",
      "还看什么书呀，我这儿就有半个。勺子给你。"
    ]
  ],
  [
    [
      "yier-mop.gif",
      "布布，抬一下脚，我拖到你这儿啦。"
    ],
    [
      "bubu-mop.gif",
      "抬了。另一只往哪儿放？"
    ],
    [
      "yier-vacuum.gif",
      "先站我这边。桌底的饼干渣我来吸。"
    ],
    [
      "bubu-fold.gif",
      "那我把抹布叠好。小心，你脚下也湿。"
    ]
  ],
  [
    [
      "yier-giverose.gif",
      "布布，手伸出来。给！"
    ],
    [
      "bubu-giverose.gif",
      "你也买了花？我这朵藏一路了。"
    ],
    [
      "yier-fafa.gif",
      "怪不得你一路都不肯跟我牵手。"
    ],
    [
      "bubu-rose.webp",
      "现在能牵了。两朵先放一起。"
    ]
  ],
  [
    [
      "yier-hat.webp",
      "布布，我把帽子压这么低，你还认得我？"
    ],
    [
      "bubu-hat.webp",
      "认得。你是不是又在偷看我认没认出来？"
    ],
    [
      "yier-hood.webp",
      "……那你也把耳朵藏好，我来猜。"
    ],
    [
      "bubu-hood.webp",
      "小宝，你还没猜就笑了。"
    ]
  ],
  [
    [
      "yier-sleep.gif",
      "睡了吗，布布？"
    ],
    [
      "bubu-doze.gif",
      "你刚问过。我差一点就睡着了。"
    ],
    [
      "yier-doze.gif",
      "噢……那我小声一点问。"
    ],
    [
      "bubu-daze.webp",
      "小宝，你往我这边挪一点就知道了。"
    ]
  ],
  [
    [
      "yier-moto.gif",
      "再抱一下我就出门。"
    ],
    [
      "bubu-call.gif",
      "喂？你才骑到楼下就想我啦？"
    ],
    [
      "yier-taxi.gif",
      "才没有。你说一起吃饭，还来不来呀？"
    ],
    [
      "bubu-work.webp",
      "来了来了！刚下班，给我留半边凳子。"
    ]
  ],
  [
    [
      "yier-laundry.gif",
      "咦，我明明丢进去两只袜子。"
    ],
    [
      "bubu-laundry.gif",
      "你摸摸被套，昨天那只也是它吞的。"
    ],
    [
      "yier-quilt.gif",
      "还真有！我抖了半天，它才肯吐出来。"
    ],
    [
      "bubu-quilt.gif",
      "给我吧，趁另一只还在，赶紧晾一起。"
    ]
  ],
  [
    [
      "yier-game.gif",
      "布布，快来看！这关我练了好久。"
    ],
    [
      "bubu-pose.gif",
      "看着呢。哎，你刚才是不是差一点？"
    ],
    [
      "yier-pose.gif",
      "什么差一点，我是特地回来接你的。"
    ],
    [
      "bubu-huh.gif",
      "那你等等我。刚才是谁喊救命来着？"
    ]
  ],
  [
    [
      "yier-cheer.gif",
      "布布，再高一点！我看着呢！"
    ],
    [
      "bubu-swing.webp",
      "你光在底下给我鼓劲，你也来嘛。"
    ],
    [
      "yier-swing.webp",
      "上来啦。诶，刚才你荡这么高的呀？"
    ],
    [
      "bubu-hi.png",
      "怕啦？看我这边，我在呢。"
    ]
  ],
  [
    [
      "yier-lollipop.gif",
      "这颗糖也太大了，我得吃到什么时候呀。"
    ],
    [
      "bubu-lollipop.gif",
      "我的都快没了。"
    ],
    [
      "yier-sugar.gif",
      "你又咔嚓咔嚓咬掉了吧？"
    ],
    [
      "bubu-pout.gif",
      "嗯……别逗我了，还粘着牙呢。"
    ]
  ],
  [
    [
      "yier-daze.webp",
      "布布？跟你说话呢，怎么没声了？"
    ],
    [
      "bubu-desk.webp",
      "下巴一搁上来，我就不想抬了。"
    ],
    [
      "yier-getoff.gif",
      "那我先下班喽？"
    ],
    [
      "bubu-missyou.webp",
      "等等我！刚才还困着，听见你说走就好了。"
    ]
  ],
  [
    [
      "yier-peek.webp",
      "藏好了！不许从门缝里看。"
    ],
    [
      "bubu-call.gif",
      "那我打个电话。喂，小宝？"
    ],
    [
      "yier-shy.gif",
      "喂……哎呀，你怎么还带打电话的！"
    ],
    [
      "bubu-poke.webp",
      "我本来没找着，你一笑我就听见了。"
    ]
  ],
  [
    [
      "yier-crown.gif",
      "布布，看看我今天像不像个大厨？"
    ],
    [
      "bubu-feed.gif",
      "像。就是大厨头上还坐着一只等饭的熊。"
    ],
    [
      "yier-serve.gif",
      "下来啦，给你端着呢，小心烫。"
    ],
    [
      "bubu-dress.webp",
      "好香，我都换好吃饭的衣服了。"
    ]
  ]
]

ART_HASHES = {
  "yier-milktea.gif": "8e58e723633367921b7ae86b291647e19911acecf259b6e7b26ceccb979a45a0",
  "bubu-bottle.gif": "72587731ebad43889f6d1e55d2a64226c3eb1d51b97c5612342907c6f57ae6d3",
  "yier-bottle.gif": "4ca728840156f6cbdc78f530c0fa709c75c554ce3837b60b5381dd929eadba8c",
  "bubu-crown.gif": "a53d95873933a36a34b9622b278827da3b17ea7587ba2bcc19e198e28259b0bd",
  "yier-read.webp": "6a22c02693506750ab9bce78a084afa590a532b8b81de20696331a6c458ccdd9",
  "bubu-read.webp": "0ccf08477b3790e63e82d11e1f8b4de9ad04110b1a175abffdeea1afbaaacf28",
  "yier-book.gif": "652efd8c0473bec65469728d9e3b0d57d8a20b3035f2284f8a6b45e96996442e",
  "bubu-melon.webp": "2a958dad9508f374413603e6a830b1cea85251bd3a89e637d8c63b13c761c49b",
  "yier-mop.gif": "662e03b39455ff1032b89d61473c8e61d5e61e84182ce8f8b2cdb9169e35eb57",
  "bubu-mop.gif": "0e5ed7a36a75ed6c5888e43565382362c4c7f9def94b4733d5df3d1a9e2d619d",
  "yier-vacuum.gif": "b0a25c8c11fa0d015974fe6344f583caa19e22bc992d62a92f40a2d46c3468ed",
  "bubu-fold.gif": "c6f4261c741ddc190fcff670b7e91f86d8e710244701a8af0a03aca7c0036a53",
  "yier-giverose.gif": "168fb8696dc583b5a067de79dbdc2000887077abec36baf02b498c6aa2342b6d",
  "bubu-giverose.gif": "eda47968854df0430715c2008454ef0c1b851b5f91efa561e791309686a44656",
  "yier-fafa.gif": "a8dc0b7fba843bd15964f5391a821f6537ac8d03724df2c362ae0b3bdd3386e0",
  "bubu-rose.webp": "5d03feefbc3576930cb463a1b6c91b73193d20e95ed0ef4c7606c0b594fd599d",
  "yier-hat.webp": "66578c6c7de34e696f7a9bfd863d5e6728699e61bd63c9872925c32f72d1f8cc",
  "bubu-hat.webp": "9cbb4bad9d7ef29ada31a964c1e28675f4b10b72a3a4e49a42551c66fb7f649a",
  "yier-hood.webp": "08f6c9cebb2f837c663d808d47815d7b9a98d4b73ed21296eab25c557769edd7",
  "bubu-hood.webp": "8fac44d0d6fb83a22d9ca74fccfe1eb3b1f3623ca8a8955670973ca8f8620a04",
  "yier-sleep.gif": "fd21338f82b55ada9dc4f5bbcbcd39f9aa2b289ad8ffde5742d62cf1140aa1f5",
  "bubu-doze.gif": "dd757b54bc596a36af972d8f09a26668db3570f3639ec24541c16e330de2dc80",
  "yier-doze.gif": "f7db45491922e538edad096dfa9dab29c97b52bb81baf276fea8fa822e9634d2",
  "bubu-daze.webp": "dbb8ea1717fe841282d1dbd2fc5db68867d5b7badb180170f596ab78dd2727ed",
  "yier-moto.gif": "02d4465249489557686807758af79a053a16bde76ac86ff643850a472bb393af",
  "bubu-scooter.webp": "dd56a32c287a9da861edcf38c99d87db2233129ca9b142d1a667877f1f247115",
  "yier-taxi.gif": "c6b4389dbbb78128febd35b1381de5b43fee977279ba14fc52e3efa889af8159",
  "bubu-work.webp": "d1d0dc1f12f6637789c5458c77fe28b3d67e100ef766afa39bd7ea14b06ed6d7",
  "yier-laundry.gif": "77ad20052850ea31cb880a60a94863fe316f3d54a271f99368c7d346696ceb01",
  "bubu-laundry.gif": "32bd22e075324f9ada628e48d583fe05315f3b55ec86e4494db3a9e66a8c88c8",
  "yier-quilt.gif": "ff43bce3c3603a5d57e7fc6dfdcf1ecce9c9ef74395d3020dc02db524c023fba",
  "bubu-quilt.gif": "7542b84dd4ed7cbb29b805e21d8613e65b0d891b22be437f5d0f40366da5c399",
  "yier-game.gif": "4f67e0e50515372ce18d733f66d79b88b532fdf18d11a846560434764002baba",
  "bubu-pose.gif": "784d15ec3420dda73927e8901a07e94239c1a598060fa30192f21fa0c8f9987e",
  "yier-pose.gif": "0489e8b11de8c34c920b2ddf0b23d789690cd0b79d136996165f95d75dfc2035",
  "bubu-huh.gif": "5603d74be1fcce99fb1086e7f41b336418a90d88e792435bf232129bc58f6654",
  "yier-cheer.gif": "ec112201f7dc31fc649ef35ef6915572a4b7561eabc789bf48859afddb64ac51",
  "bubu-swing.webp": "66c0fee026117d1437e1b50ed5a8f1d2ed7e8550bfa5877feb422f7360913286",
  "yier-swing.webp": "9a9bf77d2118de3ce42299e9ab9d16e3c3c9b55c594fbf27ffb02c17fdde1cce",
  "bubu-hi.png": "ccd7499a4c8bddea7c1c6609fb31ab82d8cd53286450991e7b1b2f94cb9ae656",
  "yier-lollipop.gif": "832e6dbacae2e02fc9021a592be41c3736e3cf6acaf53b73a99dd345b2e29084",
  "bubu-lollipop.gif": "e895dda1d5bc0332c164cf663ea0b574ceb80c10d0db4299f85dc675f88b6b5c",
  "yier-sugar.gif": "355ccbaa26b420af9b4ce93fbf9ca16f664feb8db8ae6b542f95df6726f26b4d",
  "bubu-pout.gif": "538260f5032c7f253ef73ca978edfd08d3b4c15ff849da7083d2c3f17a6a5c1c",
  "yier-daze.webp": "14ec185c615128408a5032918525bc29ea03b37061277ded7a429647dd53e3ad",
  "bubu-desk.webp": "7dc89563ff99555193bcf76d912ba610872ae267684b1e92108c19fc75e9d848",
  "yier-getoff.gif": "8b1a5cc888d71f2b7c87b52ad7ff1dcbbe21207ab73a79b129e1bcce55f7fcef",
  "bubu-missyou.webp": "494d427449814b40e22f7bea21f0bbf0d3a9c7f5bab1a356199ed57a42163241",
  "yier-peek.webp": "4228966fbbe8eef695c5df3d21693c7b0318d6cc11e30f7653de520a80dbd2bb",
  "bubu-call.gif": "3fdb7933c2f11cb623626ef75ac2d7b5a604f5e0dbddd9eddf046893243a8201",
  "yier-shy.gif": "fcdbb1c0358e616a923305e3b65661a078c46c43949f45d4758eca902692792e",
  "bubu-poke.webp": "3dc6fbd5ded7154120e8d7aa993061f9878b9ba2ad244cfaa97e1daddae857ee",
  "yier-crown.gif": "8609b4a1d9e80740b003f997920587426eec5d045ca2d3daab86deeff9fac1dc",
  "bubu-feed.gif": "72a637f0d16ea4f16420b44faee6e4948fa276594bf54ca97ba62f9df2a75ad3",
  "yier-serve.gif": "55a2bf96d25a11698023262f7d12119ca12953a879703df3acc975b8225dc248",
  "bubu-dress.webp": "2aa140f4a2c86cfc324fc623e726e712f62e8431c61cdc9544e122a527d768cc"
}

PAIR_HASHES = {
  "yier-peck.gif": "d500c9e91b41c5e48bfcc8575f367657ff3ed7bde1e334da820f0ae6524dc4a3",
  "bubu-hug.webp": "0e67e1b1c9ff67bd4fafc7d8728685db72838a8abacb527ea41ee509e5b2b49b",
  "yier-cuddle.webp": "39b62bfd92e9ec434967b84e6582d5762eee4a54cb4452a8a8b3174e97d1f04d",
  "bubu-cuddle.webp": "16a2a4a1c546a10f1e634c9670860c3ac668058260509871efc363e38773936a",
  "yier-kiss.gif": "7a291e6f0fd88b93d0d0389893b6ec0a9f01bd8540ce58de3279e4e83027fac9",
  "bubu-peck.gif": "5f53d8c5275ead6d3abb5e83c08d70119626460ebe71afd76c20c0440e1ab5a7",
  "yier-pack.gif": "9201685f8828eec95832c1627ad24c3f4a3a3df13727bd9e52350dc616c46e65",
  "yier-poke.webp": "b5a073cb20ab3c25df659fed105e59950c3961d01e4e4541e680ffdc3981a871"
}
ART_HASHES.update(PAIR_HASHES)


# Each duet keeps both characters on screen for all four lines.
DUET_START = len(STORIES)
STORIES.extend([
    [
        ('bubu-fairy.webp', '今天怎么这么黏呀，一步都不肯自己走？'),
        ('bubu-feed.gif', '想赖在你身上一会儿。重不重？'),
        ('yier-feed.gif', '刚才有一点点。现在换我，你说呢？'),
        ('yier-missyou.webp', '你再靠稳一点。我还想这么背着你走一会儿。'),
    ],
    [
        ('yier-missyou.webp', '布布号，还有一个座位吗？'),
        ('yier-feed.gif', '有，抓稳我的耳朵……哎，轻点！'),
        ('bubu-fairy.webp', '揉揉。换我背你，这回不收车票。'),
        ('bubu-feed.gif', '那我赚了，还有个软乎乎的专座。'),
    ],
    [
        ('yier-cuddle.webp', '布布，我本来都忍住了，一见你又想哭。'),
        ('yier-cuddle.webp', '那就哭一小会儿。我给你拍拍。'),
        ('bubu-cuddle.webp', '我好些啦。布布，你也靠过来呀。'),
        ('bubu-cuddle.webp', '嗯……刚才顾着哄你，我也想被拍拍。'),
    ],
    [
        ('bubu-hug.webp', '布布，今天能不能多抱一会儿？'),
        ('bubu-hug.webp', '能呀。你想松手了再告诉我。'),
        ('yier-work.webp', '我好啦。咦，你怎么还没松手？'),
        ('yier-work.webp', '刚刚那下是你要的。这下是我想抱你。'),
    ],
    [
        ('yier-poke.webp', '布布？戳一下。还在气我呀？'),
        ('bubu-poke.webp', '还有这么一丁点。戳回去就只剩半点了。'),
        ('yier-peck.gif', '那我亲一下，剩下半点呢？'),
        ('bubu-peck.gif', '早没啦。这个是我自己想亲的。'),
    ],
])
DUET_IDS = tuple(range(DUET_START, len(STORIES)))
STORIES.extend([
    [
        ('yier-comb.gif', '看这两根灯，想走哪边我就照哪边。'),
        ('bubu-cow.webp', '小宝，先照这边，我衣服还没挑好。'),
        ('yier-dress.webp', '那跟我穿一样的？红的这件。'),
        ('bubu-dress.webp', '好看。你先走两步，我跟着你。'),
    ],
    [
        ('yier-rose.webp', '布布，你车后面也有一颗气球诶。'),
        ('bubu-dry.webp', '你一眼就看见气球，没看见我在等你呀？'),
        ('yier-horn.webp', '看见啦，我这就骑过来。'),
        ('bubu-dry.webp', '那我慢点。两颗气球挨在一起才好看。'),
    ],
    [
        ('yier-wash.gif', '布布，你那盆怎么越洗泡泡越多？'),
        ('bubu-wash.gif', '我刚想把手冲干净，又摸到肥皂了。'),
        ('yier-polish.gif', '难怪地上也滑溜溜的。你先站稳，我擦这边。'),
        ('bubu-polish.gif', '嗯。我把你脚边这摊也擦了。'),
    ],
    [
        ('yier-nowork.gif', '我跟被子商量过了，再躺五分钟。'),
        ('bubu-sleepy.webp', '你倒是能商量。我眼睛都快贴桌上了。'),
        ('yier-horn.webp', '那我出门给你带早饭，还是热豆浆？'),
        ('bubu-phone.webp', '嗯。给你发个小心心，算我付过跑腿费啦。'),
    ],
    [
        ('yier-rope.gif', '这回帮我数准啊，我想知道能跳几个。'),
        ('bubu-crown.gif', '一、二……'),
        ('yier-pout.gif', '哎，我在！……你是在数呀？'),
        ('bubu-huh.gif', '怪我。一喊你名字你就回头，这回我用手比。'),
    ],
    [
        ('yier-pupu.webp', '你先别看我，我还没准备好。'),
        ('bubu-pose.gif', '好了没有呀？我眼睛都闭酸了。'),
        ('yier-magic.gif', '好啦，转过来！看我的大魔术。'),
        ('bubu-phone.webp', '刚刚那下能再来一次吗？我光顾着看你，高兴得忘拍了。'),
    ],
    [
        ('yier-clap.gif', '我赌你忍不了三秒。'),
        ('bubu-surrender.webp', '戴成这样也算吗？你刚才明明就笑了。'),
        ('yier-tongue.gif', '那是热身。再看我这张脸。'),
        ('bubu-huh.gif', '等会儿，你别动。我要把这张记住，下次不开心就想它。'),
    ],
    [
        ('yier-back.gif', '布布，转过来之前你先猜，我手里有什么？'),
        ('bubu-ride.webp', '我只猜得出，你是想让我靠近一点。'),
        ('yier-fairy.webp', '那还猜什么呀，过来。'),
        ('yier-work.webp', '来了。今天换你先抱紧，好不好？'),
    ],
])
ART_HASHES.update({
  "bubu-cow.webp": "ea45d0f99221149d8f046b3c5ea43a7613bbc05ca1e920f30db5181bef4a0524",
  "bubu-dry.webp": "24e1379e539e8fa5303803e0017ad1045406623ca1eae0cef2373469a397b842",
  "bubu-fairy.webp": "aa9f08a7cdda36532d64ecff8c4a5788aace7603bbd4a0ef607fb68d19b1a34f",
  "bubu-phone.webp": "b25851e0a1367caa02064e6dfd4c1257c943491af9441a6e28a23ab02b5a4f0d",
  "bubu-polish.gif": "0415dbfe417b902854e3d36b6e258d2f7fcc54b8d12a12fb3a0d9c4fa2e9e047",
  "bubu-ride.webp": "1f343f683f651c892514ef0a860635b3985dc297c8c73530323ce2155449e877",
  "bubu-sleepy.webp": "5e4af56fdddf420df72ca1768de0cffe532a6e9a948931ce0013a60424a564ca",
  "bubu-surrender.webp": "77eea3064af1076fb4056d2af8bdb821568569205c0de5cfa536ecbf5118a075",
  "bubu-wash.gif": "b5df23fb83c50e42aefe6da69c5d0eec0363382c88384c3d1ab2237041278ac3",
  "yier-back.gif": "2904022741062747ec42f50375b450827c5ac1aa8d63efb9ea3a7b75a65b0e5a",
  "yier-clap.gif": "0f8d116b5595857a45da55f58ce8a6f3b2871b4d9243823a17bd7a384655293c",
  "yier-comb.gif": "53da2459ad312efb83cf313565320432fc205b78ed180e56a5f393c0fb4bcffb",
  "yier-dress.webp": "7b9fb4fdeed5b8a0cc97fcc45b5c3084e20828e911420d7212d7d3b34ca28e6d",
  "yier-fairy.webp": "8456250952128a6af07334356bddd626993853fafbbd088f0e41f7eb12a2f6b3",
  "yier-feed.gif": "d4bba4cac1b54b427149a866b9794289341d54bc3f92693e94a488ecac0adf70",
  "yier-horn.webp": "83615606927f55245f28173ce626ce9b00378e27669837665d5b2fc181c20ab0",
  "yier-magic.gif": "e8a310186f4ff2fa8f8baa163b42431f6898f168681fa844b9f36ce433f9c414",
  "yier-missyou.webp": "f225f3535ddd40a0dd6666d36d08c0586b79038fbb38ed0383a608e83486a0df",
  "yier-nowork.gif": "b964272e39c69ea886c1ccf11bfbb33e64bf5061f09ff8446a28e9b2e8fd0891",
  "yier-polish.gif": "1820594eb1e3e8703cf7d8ce8e4fec24e68c3b01e47b458bcd10f99171a1852b",
  "yier-pout.gif": "a93ad259bc4bcbf2bd8c823e81bb9062f1255a47b1c0bc334ac6de8b3347fb42",
  "yier-pupu.webp": "3aa787296a35ef2e8d7f7ed5ed5baccca06a541a50f8eae56ca4b6cb8af69312",
  "yier-rope.gif": "6eca7e75e657da2fbb695ff900ecdcb2bd870dc810fb03469e7125b854d129bb",
  "yier-rose.webp": "0b239820810103002a9c48e12630f2066709a12c1de6b483baa2d6b569107973",
  "yier-scooter.webp": "946382dc04d5ffe3d9abc36914a56ae263b24de57c21a9c7167ae6a7019055c5",
  "yier-tongue.gif": "d310b4676c3ba28df15d4151dc7b6301cebd78435320b718ef3c813ba6a9dd0c",
  "yier-wash.gif": "446ef42dc89fafa3952eeb7f72c227b760ae27d21d20a5c5d30a7d449c9a3117",
  "yier-work.webp": "41e843feb35f1108e3d5d5a6ab9a3036887ca1dc8e300acf87b90355ff421c7d"
})
PAIR_HASHES.update({name: ART_HASHES[name] for name in ['bubu-fairy.webp', 'bubu-phone.webp', 'yier-feed.gif', 'yier-missyou.webp', 'yier-work.webp', 'bubu-feed.gif', 'bubu-poke.webp']})

ART_HASHES.update(EXTRA_HASHES)
PAIR_HASHES.update({name: digest for name, digest in EXTRA_HASHES.items()
                    if name.startswith("pair-") or name == "bubu-embrace.gif"})


# 家务小剧场也可从右键菜单单独点播。
_chore_start = len(STORIES)
STORIES.extend([
    [
        ("yier-game.gif", "布布，刚才扫过去的，是不是我掉的东西？"),
        ("bubu-sweep.png", "这个小圆片？我差点把它扫走了。"),
        ("yier-game.gif", "对！贴在我手机背面的，刚才还在呢。"),
        ("bubu-sweep.png", "给。你贴牢一点，下回我可认不出它了。"),
    ], [
        ("yier-broom.gif", "布布，别把那点渣扫过来，我刚扫到这儿。"),
        ("bubu-broom.gif", "我也刚扫到这儿。咱俩把它来回送几趟啦？"),
        ("yier-bin.gif", "噗。袋子给我，这次它哪儿也别去。"),
        ("bubu-recycle.gif", "总算装好了。走，扔完一起回去歇着。"),
    ], [
        ("yier-game.gif", "布布，你喊我啦？我把声音关小点。"),
        ("bubu-vacuum.gif", "嗯，把你那个蓝垫子抱起来一下。"),
        ("yier-hug.webp", "抱着呢。底下是什么呀？"),
        ("bubu-sweep.png", "你昨天找的糖。幸好你抱得快，差点被我吸走。"),
    ], [
        ("yier-bottles.gif", "你听，我走一步，它就叮一下。"),
        ("bubu-bottles.gif", "我这袋怎么不响？等我也晃晃。"),
        ("yier-clap.gif", "响啦！你照这个拍子来，慢一点。"),
        ("bubu-drum.gif", "咚、咚……怪不得刚才拎得累，原来我还兼着打鼓呢。"),
    ], [
        ("yier-wash.gif", "布布，你看盆里这团泡泡像什么？"),
        ("bubu-laundry.gif", "像只小熊。别搓它的耳朵，等我看一眼。"),
        ("yier-quilt.gif", "熊游走了。你把洗好的那条递过来吧。"),
        ("bubu-fold.gif", "干的我已经叠好了，湿的给你晾。"),
    ], [
        ("yier-mop.gif", "布布，这排脚印怎么跟着我走呀？"),
        ("bubu-mop.gif", "你往后看。大的那排才是我的。"),
        ("yier-pout.gif", "小的……噢。怪不得我越拖越多。"),
        ("bubu-sweep.png", "你在干的地方等我。最后这两步我倒着擦出去。"),
    ], [
        ("pair-vacuum.gif", "布布，脚借我抬一下，就差沙发前面了。"),
        ("pair-vacuum.gif", "抬着呢。要不要把我连沙发一起搬走呀？"),
        ("pair-wash.gif", "沙发留下，你可得来帮我洗衣服。"),
        ("pair-wash.gif", "这不来了嘛。给我挪一点盆边儿。"),
    ],
])
CHORE_IDS = (2, 7, 21, *range(_chore_start, len(STORIES)))
DUET_IDS += (len(STORIES) - 1,)

_duet_start = len(STORIES)
STORIES.extend([
    [
        ("pair-cart.gif", "布布，推慢点，我刚刚是不是看见牛奶了？"),
        ("pair-cart.gif", "看见了。你拽的是我袖子，小车没刹车。"),
        ("pair-grocery.gif", "拿到啦。诶，你什么时候把菜也买好了？"),
        ("pair-grocery.gif", "你在那儿挑哪盒牛奶上的小牛更可爱的时候。"),
    ], [
        ("pair-picnic.gif", "布布，你看水里有只白熊在学我。"),
        ("pair-picnic.gif", "我也看见一只棕熊。要不咱俩一块挥手？"),
        ("pair-picnic.gif", "它们连停下来都跟我们一模一样！"),
        ("pair-picnic.gif", "那就让它们陪我们发会儿呆，谁也别动。"),
    ], [
        ("pair-dance.gif", "今天教你一支只用两步的舞，先往左。"),
        ("pair-dance.gif", "等等，是你的左，还是我这只爪子的左？"),
        ("pair-dance.gif", "咱俩肩并肩站好，现在左边一样啦。"),
        ("pair-dance.gif", "学会了！再跳一遍，这回换我喊拍子。"),
    ], [
        ("pair-seesaw.gif", "我这边翘起来啦！你刚刚是不是偷偷使劲了？"),
        ("pair-seesaw.gif", "是我脚尖碰到地了。我收起来，你试试。"),
        ("pair-seesaw.gif", "刚好停在中间！先别动，我数三下。"),
        ("pair-seesaw.gif", "一、二……哎呀，你一笑，板子也跟着晃啦。"),
    ], [
        ("pair-grocery.gif", "今晚还吃鸡蛋吗？家里剩两颗。"),
        ("pair-grocery.gif", "够了，再拎把青菜。你想吃嫩一点的？"),
        ("pair-dinner.gif", "嗯，就你碗里那种。给我尝一筷子。"),
        ("pair-dinner.gif", "给。咱俩明明是同一盘，你怎么总觉得我碗里的香？"),
    ], [
        ("bubu-embrace.gif", "布布，你是不是有句话想说？"),
        ("bubu-embrace.gif", "嗯……你能不能也回抱我一下？"),
        ("yier-work.webp", "这样够紧吗？你平时抱我就是这么紧的。"),
        ("yier-work.webp", "原来这么舒服啊。那你再抱一会儿嘛。"),
    ],
])
DUET_IDS += tuple(range(_duet_start, len(STORIES)))

STORIES.extend([
    [
        ("yier-game.gif", "刚才就是在这里掉下去的。我有点不敢按。"),
        ("bubu-pose.gif", "你看着桥，我看着你。掉了咱俩一起笑。"),
        ("yier-game.gif", "过去了！你看见没有！"),
        ("bubu-crown.gif", "看见啦。这回轮到我了，你也得坐这儿陪着。"),
    ], [
        ("yier-sing.gif", "试音试音，最后一排听得见吗？"),
        ("bubu-drum.gif", "听得见！我敲两下，你就开唱。"),
        ("yier-sing.gif", "啦——哎，我把你的鼓点唱进去啦。"),
        ("bubu-drum.gif", "那就留着！这段只有咱俩唱得出来。"),
    ], [
        ("yier-umbrella.gif", "我的伞还在滴水，你那边呢？"),
        ("bubu-umbrella.gif", "也在滴。往外挪点，别滴你鞋上。"),
        ("yier-leaf.gif", "那我拿片叶子顶着，你还认得我吗？"),
        ("bubu-flower.gif", "认得。叶子底下那只一直在偷笑。"),
    ], [
        ("yier-cook.gif", "布布，帮我看一眼，鸡蛋该翻了没？"),
        ("bubu-read.webp", "书上说边边翘起来就行。你那边翘了吗？"),
        ("yier-cook.gif", "翘啦！快拿碗，我怕再等就糊了。"),
        ("pair-dinner.gif", "给。边上这块脆的留给我，我就喜欢这口。"),
    ], [
        ("yier-cover.gif", "布布，找找我。给你个提示，往桶边看。"),
        ("bubu-huh.gif", "奇怪，桶里怎么有颗会眨眼的汤圆？"),
        ("yier-tongue.gif", "汤圆还会这样，略！"),
        ("bubu-pose.gif", "好了，认出来了。小心点，别笑得掉回桶里。"),
    ], [
        ("yier-cola.gif", "布布，我刚才喝一口，可乐泡泡蹦到鼻子上了。"),
        ("bubu-bottle.gif", "你喝太急啦，学我，小口一点。"),
        ("yier-clap.gif", "你教得那么认真，怎么自己不说话了？"),
        ("bubu-pout.gif", "……我嘴里这口还没咽。你再逗我就要喷了。"),
    ], [
        ("yier-fee.gif", "查点心啦，布布，西瓜往哪儿藏呢？"),
        ("bubu-melon.webp", "没藏。中间最甜的那勺，我给你留着呢。"),
        ("yier-shy.gif", "那你吃哪儿呀？过来，咱俩分一口。"),
        ("bubu-embrace.gif", "我先抱一下。刚才听见你要分我，我就想抱了。"),
    ], [
        ("yier-phone.webp", "我给你发了张照片。猜我在哪儿？"),
        ("bubu-phone.webp", "你枕头旁边？我在照片里看见它了。"),
        ("yier-behind.gif", "那是刚才拍的。你再猜，先别回头。"),
        ("bubu-hug.webp", "不用猜啦，你在我背后憋笑呢。过来。"),
    ],
])


_duet_start = len(STORIES)
STORIES.extend([
    [
        ("pair-dance.gif", "布布，我编了一个只教给你的舞。"),
        ("pair-dance.gif", "耳朵竖好了。第一步呢？"),
        ("pair-dance.gif", "阿达哒，蹦到你旁边！好啦，教完啦。"),
        ("bubu-embrace.gif", "那我学会了。最后这一步，是不是还可以抱一下？"),
    ], [
        ("yier-cuddle.webp", "布布，往旁边挪一点，我想靠着你。"),
        ("yier-cuddle.webp", "给你靠。等会儿我也想借你枕一会儿。"),
        ("bubu-cuddle.webp", "来呀，现在就换。我拍拍这边，够不够轻？"),
        ("bubu-cuddle.webp", "嗯。你手先别拿走，我刚找到最舒服的地方。"),
    ], [
        ("pair-picnic.gif", "水里那只布布，怎么一直看着我呀？"),
        ("pair-picnic.gif", "因为岸上这只也在看你。"),
        ("pair-picnic.gif", "那我朝他笑一下，你有没有收到？"),
        ("pair-picnic.gif", "收到了。你看，我嘴角先翘起来的。"),
    ],
])
DUET_IDS += tuple(range(_duet_start, len(STORIES)))

STORIES.extend([
    [
        ("yier-game.gif", "咔哒。咦，我只按了一下，怎么响两声？"),
        ("bubu-sweep.png", "另一声在我这儿。拖把碰桌腿了。"),
        ("yier-game.gif", "那你先拖，我等那声咔哒再按。"),
        ("bubu-sweep.png", "你倒会玩。我拖个地，还给你配上音了。"),
    ], [
        ("pair-grocery.gif", "布布，篮子里这个空是留给谁的？"),
        ("pair-grocery.gif", "你都回头看那盒饼干三次了，你说呢？"),
        ("pair-cart.gif", "嘿嘿。那咱们回去拿？"),
        ("pair-cart.gif", "坐稳。回家你挑第一块，第二块我想自己挑。"),
    ], [
        ("pair-seesaw.gif", "布布，你看，我现在比你高啦！"),
        ("pair-seesaw.gif", "嗯？那我蹬一下，你再看。"),
        ("pair-seesaw.gif", "等会儿，停在中间。我想离你近一点。"),
        ("pair-seesaw.gif", "那我轻轻落下来。刚才在下面，都看不清你笑什么。"),
    ], [
        ("yier-cuddle.webp", "布布，你拍一下停一下，是手酸了吗？"),
        ("yier-cuddle.webp", "没。我一停，你就悄悄往我这边蹭一点。"),
        ("bubu-cuddle.webp", "被你发现啦。来，换你靠着我。"),
        ("bubu-cuddle.webp", "那你也停一下嘛。我也想往你那边蹭。"),
    ],
])
DUET_IDS += tuple(range(len(STORIES) - 3, len(STORIES)))

# 布布先开口的同框片段，每组四句都跟着同一个动作走。
BUBU_DUETS = {
    "pair-bench.gif": (
        "小宝，给我留一口。我这份怎么没你的香？",
        "张嘴。你刚才明明也是从这盒里拿的。",
        "可你递过来的这一口，我就觉得香。",
        "那下一口你递给我，我也试试。"),
    "pair-cheek.gif": (
        "一二，你先别转头，脸借我一下。",
        "这边吗？你鼻尖碰到我啦。",
        "嗯。今天想我先亲你。",
        "那这边给你，另一边留给我亲回来。"),
    "pair-quiltshare.gif": (
        "小宝，你那边被角还多吗？",
        "给你一点。咦，你那边明明盖得好好的。",
        "嗯。我就是想跟你挨着说句晚安。",
        "那你小声说，我耳朵已经凑过来啦。"),
    "pair-twostep.gif": (
        "小宝，等我一下，我总慢你半拍。",
        "那你先迈，我跟着你。左脚还是右脚？",
        "我也没记住……我就想跟你挨着跳。",
        "好呀，你往哪边晃，我就往哪边晃。"),
    "pair-selfie.gif": (
        "你拍完先别动。我还没挤进镜头呢。",
        "都看见你的耳朵啦。还要往哪儿挤？",
        "想跟你穿在同一个领口里。现在拍嘛。",
        "拍好啦。这张洗两份，咱俩一人揣一张。"),
    "pair-bikes.gif": (
        "一二，你骑慢点，我车铃都快按冒烟了。",
        "啊？我以为你在给我加油呢！",
        "叮一下是慢点，叮两下才是加油。",
        "那你快叮两下，前面有个小坡！"),
    "pair-swings.gif": (
        "小宝，荡上去的时候帮我看一眼，墙那头是什么？",
        "看见啦！一对棕耳朵。",
        "那是我呀。你一直往旁边看呢？",
        "嗯。墙哪有你好玩，再荡一次。"),
    "pair-dryer.gif": (
        "转过来一点。这只耳朵还湿着呢。",
        "这边刚吹过，nono 哥。",
        "刚才是谁嫌暖和，把头又转回去了？",
        "……那你装作没吹过嘛。"),
    "pair-ices.gif": (
        "小宝，你那碗好吃吗？",
        "你吃一口就知道了。哎，小口！",
        "勺尖这么一点也叫大口呀？",
        "我说晚了。你那碗也给我挖一下，咱俩就平了。"),
    "pair-camera.gif": (
        "等下，我这边耳朵进镜头了吗？",
        "进了。你再往我这儿挤一点。",
        "再挤，照片里就只剩两张脸了。",
        "对呀，我又没打算拍后面那堵墙。"),
    "pair-waddle.gif": (
        "刚刚是谁撞了我一下？",
        "我在学你走路。你往左，我也往左呀。",
        "你刚才明明往右了。",
        "嘿嘿。往右才能碰到你嘛。"),
}
_bubu_start = len(STORIES)
STORIES.extend([[(image, line) for line in lines] for image, lines in BUBU_DUETS.items()])
BUBU_FIRST_IDS = tuple(range(_bubu_start, len(STORIES)))
DUET_IDS += BUBU_FIRST_IDS

# Each beat pairs the on-screen action with a specific take from the bear voices.
COMFORT = [
    [
        ("bubu-poke.webp", "阿哒哒……我在外面忍了一路。", "yier-bear-0"),
        ("bubu-embrace.gif", "过来，小宝。在我这儿不用忍。", "bubu-bear-1"),
        ("bubu-embrace.gif", "呜哇……你一抱我，我就忍不住了。", "yier-bear-cry"),
        ("yier-cuddle.webp", "哭吧，慢慢说。我给你拍拍背。", "bubu-bear-2"),
    ], [
        ("yier-cuddle.webp", "布布，你拍到第三下怎么就停啦？", "yier-bear-4"),
        ("yier-cuddle.webp", "我以为你睡着了，怕把你拍醒。", "bubu-bear-3"),
        ("bubu-hug.webp", "那我坐起来。这样你就知道我还醒着。", "yier-bear-5"),
        ("bubu-embrace.gif", "知道啦，第四下。还要从头数吗？", "bubu-bear-4"),
    ], [
        ("pair-bench.gif", "刚才那句阿哒哒，你听懂了吗？", "yier-bear-1"),
        ("pair-bench.gif", "前半句有点快。最后三个字是抱抱我？", "bubu-bear-5"),
        ("bubu-embrace.gif", "嗯……还有两个字，紧点。", "yier-bear-6"),
        ("bubu-embrace.gif", "这样呢？耳朵都贴到一起啦。", "bubu-bear-0"),
    ], [
        ("pair-camp.gif", "被窝里怎么还有一只小熊在叹气呀？", "yier-bear-2"),
        ("pair-camp.gif", "白天没好意思说。今天也想被你哄。", "bubu-bear-7"),
        ("bubu-cuddle.webp", "来，枕这边。我学你平时那样拍拍。", "yier-bear-7"),
        ("bubu-cuddle.webp", "嗯……你学得比我还好。", "bubu-bear-6"),
    ], [
        ("bubu-poke.webp", "一二，怎么只肯给我看后脑勺呀？", "bubu-bear-0"),
        ("bubu-poke.webp", "阿哒哒……转过来你就看见我哭啦。", "yier-bear-1"),
        ("bubu-embrace.gif", "那我闭眼抱。你看，闭好了。", "bubu-bear-2"),
        ("bubu-hug.webp", "那你先别睁开，换我抱你一下。", "yier-bear-3"),
    ], [
        ("yier-poke.webp", "我才没有生气，我在等你拉我。", "bubu-bear-4"),
        ("yier-poke.webp", "拉住啦。布布大王肯回头了吗？", "yier-bear-5"),
        ("bubu-hug.webp", "回头了……你怎么一下就抱上来了？", "bubu-bear-5"),
        ("pair-cheek.gif", "怕你又跑掉呀。啵，和好啦！", "yier-bear-4"),
    ], [
        ("pair-quiltshare.gif", "小宝，刚刚是不是做噩梦啦？", "bubu-bear-3"),
        ("pair-quiltshare.gif", "嗯，梦里我一直喊你，喊不出声。", "yier-bear-2"),
        ("bubu-embrace.gif", "你没出声我也知道。刚才你抓住我了。", "bubu-bear-7"),
        ("pair-quiltshare.gif", "那我就这样抓着睡。你别松手哦。", "yier-bear-6"),
    ], [
        ("bubu-cuddle.webp", "能再拍一小会儿吗？今天有点累。", "bubu-bear-6"),
        ("bubu-cuddle.webp", "嗯，左边也拍拍。今天辛苦这只小熊了。", "yier-bear-7"),
        ("yier-cuddle.webp", "换你躺好。刚才你也打哈欠了。", "bubu-bear-1"),
        ("yier-cuddle.webp", "被发现啦……那我也要两边都拍。", "yier-bear-0"),
    ],
]
COMFORT_IDS = tuple(range(len(STORIES), len(STORIES) + len(COMFORT)))
STORIES.extend([[(image, text) for image, text, _ in episode] for episode in COMFORT])
DUET_IDS += COMFORT_IDS
BUBU_FIRST_IDS += COMFORT_IDS[4:]

# 独幕结尾只接同一个话题；没有相应配图就保留最后一句。
STORY_CODAS = {
    0: ("pair-dinner.gif", "一二：等一下，太甜那杯我还想再尝一口。"),
    1: ("pair-dinner.gif", "一二：西瓜先放中间，咱俩都够得着。"),
    3: ("bubu-embrace.gif", "布布：花放稳了，这下两只爪子都能抱你。"),
    4: ("bubu-hug.webp", "一二：你戴什么帽子，我抱一下都认得出来。"),
    5: ("pair-camp.gif", "一二：这边暖和。布布，晚安。"),
    6: ("pair-dinner.gif", "一二：喏，位置留着呢，快坐。"),
    8: ("pair-wash.gif", "一二：嘘，没人喊。你坐过来，我再玩一次给你看。"),
    9: ("pair-seesaw.gif", "布布：这下我们坐两头，你一抬眼就能看见我。"),
    10: ("pair-dinner.gif", "一二：先吃饭。慢慢嚼，这次没人跟你抢。"),
    13: ("pair-dinner.gif", "布布：你也坐过来呀，第一口一起吃。"),
    19: ("pair-dance.gif", "一二：别光看我的脚，跟丢了我会等你的。"),
    23: ("pair-dance.gif", "一二：这次换跳舞，你喊一二，我就知道往哪儿迈啦。"),
    25: ("pair-dance.gif", "布布：你再扮一次。来，我跟你一起扮。"),
}


class StoryHistory:
    def __init__(self, path=None):
        import json
        self.path = path
        self.seen = {}
        self.recent = []
        if path:
            try:
                state = json.loads(path.read_text("utf8"))
                seen, recent = state["seen"], state["recent"]
                if isinstance(seen,dict) and all(isinstance(v,list) and all(type(i) is int for i in v) for v in seen.values()) and isinstance(recent,list):
                    self.seen = seen
                    self.recent = [i for i in recent if type(i) is int and 0 <= i < len(STORIES)][-8:]
            except (OSError,ValueError,KeyError,TypeError):
                pass

    def pick(self, name, pool):
        import json
        seen = set(self.seen.get(name, ()))
        choices = [i for i in pool if i not in seen]
        if not choices:
            choices = list(pool)
            seen.clear()
        fresh = [i for i in choices if i not in self.recent]
        if not fresh and self.recent:
            oldest = next((i for i in self.recent if i in choices),None)
            fresh = [oldest] if oldest is not None else choices
        options = fresh or choices
        recent_images = {STORIES[i][0][0] for i in self.recent[-3:]}
        i = random.choice([x for x in options if STORIES[x][0][0] not in recent_images] or options)
        self.seen[name] = sorted(seen | {i})
        self.recent = ([old for old in self.recent if old != i] + [i])[-8:]
        if self.path:
            try:
                tmp = self.path.with_suffix(".tmp")
                tmp.write_text(json.dumps(dict(seen=self.seen,recent=self.recent)), "utf8")
                tmp.replace(self.path)
            except OSError:
                pass
        return i


class StoryDeck:
    def __init__(self, pool=None, *, history=None, name="default"):
        self.pool = tuple(range(len(STORIES))) if pool is None else tuple(pool)
        self.history = history or StoryHistory()
        self.name = name
        self.current = None
        self.beat = 0

    def next(self, restart=False):
        if restart or self.current is None or self.beat == len(STORIES[self.current]):
            self.current = self.history.pick(self.name, self.pool)
            self.beat = 0
        image, text = STORIES[self.current][self.beat]
        self.beat += 1
        starts_with_bubu = self.current in BUBU_FIRST_IDS
        actor = "布布" if bool(self.beat % 2) == starts_with_bubu else "一二"
        return image, actor + "：" + text
