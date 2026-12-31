#pragma once
#include <cstdint>
#include <algorithm>
namespace map_atlas {
inline bool local_labels(uint64_t id) {
    switch(id) {
    case 0x0ee7f631665a31c9ULL:
    case 0x1361d126c99ff5c2ULL:
    case 0x24f529f1447d8af9ULL:
    case 0x2bb5a8920fce3c11ULL:
    case 0x32a369c164c4061dULL:
    case 0x385202506659ef4bULL:
    case 0x4e5e431dd2f1b7dcULL:
    case 0x5479dfe8e71cd08eULL:
    case 0x569a1545b068826cULL:
    case 0x67cef7f6744c1650ULL:
    case 0x70d695bc7198d9e4ULL:
    case 0x7698d76498a0426bULL:
    case 0x87a0f80d8bbcb4a3ULL:
    case 0x8993f0447f95db29ULL:
    case 0x94cb96f252ecdbc7ULL:
    case 0xa30ae5664a10b520ULL:
    case 0xae972042a637baecULL:
    case 0xbad5388cb10ab7dbULL:
    case 0xc29ce384f6e69958ULL:
    case 0xc96485018b3f69c3ULL:
    case 0xcd7eb7bb5dae2bc1ULL:
    case 0xd2f41aba05231f1eULL:
    case 0xd4af42e493353f9aULL:
    case 0xda60765263a2a34cULL:
    case 0xe626a76ef607c737ULL:
    case 0xee906606dc0af6c5ULL:
    case 0xfe28acfda60ccaa3ULL:
    case 0xfff6ce70a4ee7de3ULL:
        return true;
    default: return false;
    }
}
inline bool world_labels(uint64_t id) {
    switch(id) {
    case 0x1aeb38a6eac76751ULL:
    case 0x3b3d4a53a20ab84dULL:
    case 0x4773b8e9051e3cfbULL:
    case 0x57997f1112a43e44ULL:
    case 0x5b88559640469b1aULL:
    case 0x5d3c96c0e9d0451dULL:
    case 0x693fcef4a0fea45dULL:
    case 0x75b3aaeadd87da16ULL:
    case 0x774d73c8c4db8071ULL:
    case 0x795a8b83bcb46129ULL:
    case 0x7e0113f82343ef02ULL:
    case 0xb9165cbc072bb352ULL:
    case 0xdcc0c37fc9828397ULL:
    case 0xde0c82dac0b39a67ULL:
    case 0xdfffe158dcaa02c7ULL:
    case 0xe89cc89910791213ULL:
    case 0xec601cc8ea275c38ULL:
    case 0xf69ea3c668ad3529ULL:
        return true;
    default: return false;
    }
}
inline bool world_tiles(uint64_t id) {
    switch(id) {
    case 0x107f8f80f1b4360aULL:
    case 0x4af176c67ae12dc4ULL:
    case 0x8b01a597ed762608ULL:
    case 0xa6330a947ac249c2ULL:
    case 0xa743b35789249648ULL:
    case 0xb1f5acfc6bf4f627ULL:
    case 0xb466411cd4914205ULL:
    case 0xb8a2210cfc752e59ULL:
    case 0xd82c8ec7069701d9ULL:
    case 0xf0efa8489366f4f8ULL:
        return true;
    default: return false;
    }
}
inline bool world_marks(uint64_t id) {
    switch(id) {
    case 0x0946ac95f5724cc0ULL:
    case 0x504270295edb41acULL:
    case 0x51ac45b6f370187fULL:
    case 0x56d16ed4fe178025ULL:
    case 0x61e59e94e144357eULL:
    case 0x66c2ff719d7e26c9ULL:
    case 0x6ac406d6eed7c262ULL:
    case 0x6ce3d823c125b626ULL:
    case 0x9641b74c490df1b4ULL:
    case 0xa8d9c7a63ea6a8d6ULL:
    case 0xbe654b5f20d3fc31ULL:
    case 0xd9a7adfb16014250ULL:
    case 0xf4ae52f870fc9248ULL:
        return true;
    default: return false;
    }
}
inline bool event_ribbons(uint64_t id) {
    switch(id) {
    case 0x29b5900fbac4b44dULL:
    case 0x4a9915ce555c6bd1ULL:
    case 0x54bdf8bfeb480cceULL:
    case 0x6182e305f1dfad61ULL:
    case 0x814cf76a0c19994fULL:
        return true;
    default: return false;
    }
}
inline bool tutorials(uint64_t id) {
    switch(id) {
    case 0x008219d2ac9b4385ULL:
    case 0x029160a9e3dc80fcULL:
    case 0x037e35654124d472ULL:
    case 0x03ac6d6862361b01ULL:
    case 0x044fbddc6b0a06deULL:
    case 0x05fc0a1e055b91f2ULL:
    case 0x06d4837d7fa8c216ULL:
    case 0x092b15455e8ac97bULL:
    case 0x0abaaab68fd9b271ULL:
    case 0x0ad4937653ae9e75ULL:
    case 0x0b2902e461c2ed49ULL:
    case 0x0cd9e9eec6e760e6ULL:
    case 0x0e397e0a8ce2da9dULL:
    case 0x0ee67fc03fd84572ULL:
    case 0x0f738223e50d5c85ULL:
    case 0x100ec1730208565bULL:
    case 0x1161b6099da219a9ULL:
    case 0x14527191c1bd83c1ULL:
    case 0x162d7fd9691360b3ULL:
    case 0x1656022a1bdaf325ULL:
    case 0x168d190312d63068ULL:
    case 0x171f5418e3605afeULL:
    case 0x1814c58ffc93d719ULL:
    case 0x184923d8bd5fb53fULL:
    case 0x1a824c9316ebca83ULL:
    case 0x1bab60533543c06cULL:
    case 0x1f5c9c69e06f9480ULL:
    case 0x2044758f1e2c3622ULL:
    case 0x207f6a8d803a5493ULL:
    case 0x207fae41f94d3c80ULL:
    case 0x232f2e096b07f8c0ULL:
    case 0x24ac6fa35289ee20ULL:
    case 0x287fa63bbc2f5078ULL:
    case 0x2a6df48a60cde72bULL:
    case 0x2cf4d495d58f9990ULL:
    case 0x2e33e3124370c8daULL:
    case 0x2efa273bb98d7cfdULL:
    case 0x2fa3d0bf2e1a0594ULL:
    case 0x317898e58b8c9b86ULL:
    case 0x31dae516adaf1cafULL:
    case 0x3237ad1272af6734ULL:
    case 0x36d0b878fde3e3b2ULL:
    case 0x39549a93ae03881aULL:
    case 0x3b434b53b1935312ULL:
    case 0x3b5a8c24ddcf2097ULL:
    case 0x3bbf1bb56ad37ab5ULL:
    case 0x3ed1ed3ed74fdc7dULL:
    case 0x40a9490a43add38eULL:
    case 0x41651d720d379a57ULL:
    case 0x426754b408208f95ULL:
    case 0x4402d6de4f9747c6ULL:
    case 0x441fade6bc5cd7cdULL:
    case 0x455ae2cdf1e8ba27ULL:
    case 0x4c5ae26959d8519fULL:
    case 0x4d321db1e3eea20eULL:
    case 0x4e68454cd1d98d97ULL:
    case 0x50f29e578c467621ULL:
    case 0x533ce235ef06c3fdULL:
    case 0x55a7037c9fc8b220ULL:
    case 0x56f68c63d96a5383ULL:
    case 0x59308699461827ceULL:
    case 0x5bfc880617c322b6ULL:
    case 0x5c0a833b09980464ULL:
    case 0x5df54c9dece75276ULL:
    case 0x5e21b3d1d87f263fULL:
    case 0x5e87174fddeb99d2ULL:
    case 0x5ec41505eca1147aULL:
    case 0x5ec7ea2614e59a30ULL:
    case 0x5f00fce1b701015dULL:
    case 0x62001351bfe432beULL:
    case 0x628e3337f6c7cc98ULL:
    case 0x632836a31a444c07ULL:
    case 0x647b4b4e9d1aae72ULL:
    case 0x64ed3c46a7466682ULL:
    case 0x65251b03e15355bcULL:
    case 0x66be6ae3b2e63aaeULL:
    case 0x66beba5039571b43ULL:
    case 0x6839093f274b36eeULL:
    case 0x69eab67c155cf14dULL:
    case 0x6a6829fb245e7063ULL:
    case 0x6c314aae6cd1c68aULL:
    case 0x6d6fbc2908d76fbcULL:
    case 0x6eea4781f6eb995cULL:
    case 0x70d56b3b94676a81ULL:
    case 0x70e45e5b3c6fc1ebULL:
    case 0x722669ed5d5554feULL:
    case 0x734c2d18b7bfa5ecULL:
    case 0x73e0a4a0f486a37dULL:
    case 0x74b59c295a648d46ULL:
    case 0x7559bac2730e1747ULL:
    case 0x76ca5b166977df3fULL:
    case 0x76cb272dbd2ad07cULL:
    case 0x77344149b4bfed85ULL:
    case 0x77731a639be3050eULL:
    case 0x782adfdaf92e3cd0ULL:
    case 0x7845e7fb39d5ff9cULL:
    case 0x7996f1ac40767415ULL:
    case 0x7a7f5dfdbed172eeULL:
    case 0x7cf80ca4cc14a4faULL:
    case 0x7d3a35a2cb0051d9ULL:
    case 0x7dec7e4f0dacf3dcULL:
    case 0x7f9a15f5f8269060ULL:
    case 0x81f743263e85889bULL:
    case 0x833a349783e515beULL:
    case 0x8403b6bcaf9e7246ULL:
    case 0x850ac759b6628c96ULL:
    case 0x85310794ec6faa8bULL:
    case 0x87a98fb328f60105ULL:
    case 0x87d154b2e82c8232ULL:
    case 0x89c05914a3346cd9ULL:
    case 0x8a38b31bea6ae231ULL:
    case 0x8d74eda6bbad9ebdULL:
    case 0x8fd25cbbe7bd394bULL:
    case 0x901bc78892557158ULL:
    case 0x91562c024939956bULL:
    case 0x9189db5d5909faa0ULL:
    case 0x91f02039073cf632ULL:
    case 0x930353d0a3177f37ULL:
    case 0x936388ebb9387ea7ULL:
    case 0x95ade27bec844792ULL:
    case 0x9a7030bd5876c80aULL:
    case 0x9ba838bc2d16a4ccULL:
    case 0x9e0a54af9f8db9cbULL:
    case 0x9f2d75e220fd1912ULL:
    case 0x9f41fdfc9412a6a5ULL:
    case 0x9fa466f94ccc8016ULL:
    case 0xa070638c76cbfd38ULL:
    case 0xa0f8fecdc4bd4f90ULL:
    case 0xa1329ab8c2a91812ULL:
    case 0xa312f517f85f2591ULL:
    case 0xa493eccc6ef7b73bULL:
    case 0xa60c8868ceec01faULL:
    case 0xa62427fa24ffd24dULL:
    case 0xa773da7cdf270aa7ULL:
    case 0xaa4ed4290def9f33ULL:
    case 0xaa9ed798e787c1e9ULL:
    case 0xac0f9cc797b6543bULL:
    case 0xad2c6fbfb16d469cULL:
    case 0xad3b08965d8d3af0ULL:
    case 0xada9e3b0150a339fULL:
    case 0xae786035d9d2a815ULL:
    case 0xae881b3db095e856ULL:
    case 0xb12a1149be9e406fULL:
    case 0xb21bf9d518a2ad65ULL:
    case 0xb4f4a56d1def7a0cULL:
    case 0xb79ddcf7d3f4273cULL:
    case 0xb7cc5ef21be21593ULL:
    case 0xbaff959949eff563ULL:
    case 0xbba9708c998ddf6fULL:
    case 0xbbae2fe8b3f86276ULL:
    case 0xbbb23aeedff9b124ULL:
    case 0xc110d3f7405834ecULL:
    case 0xc2a28844f41f918fULL:
    case 0xc5567d230bac64a5ULL:
    case 0xc5cdefca1d5061a0ULL:
    case 0xc677a1355c2c16c2ULL:
    case 0xc70767f2a163738eULL:
    case 0xc8fcb1337c5d1857ULL:
    case 0xc9f49e6913d51b25ULL:
    case 0xcac34e14cc4402a2ULL:
    case 0xcc07cdcf45a656bfULL:
    case 0xd36bb46092a14f3eULL:
    case 0xd3908358b12d9635ULL:
    case 0xd5a58fef17f729ddULL:
    case 0xd72e41b57213ad56ULL:
    case 0xd7afc12973828da3ULL:
    case 0xd820bf27765727ebULL:
    case 0xdde9a14152a21385ULL:
    case 0xdf10277e255865d9ULL:
    case 0xdf15d24cd81396b9ULL:
    case 0xdff51f46d3fa5583ULL:
    case 0xe020751cf1f8b7b4ULL:
    case 0xe2ee874c2647b1fbULL:
    case 0xe5b0bd7ebea53951ULL:
    case 0xe61b2db1914d1a30ULL:
    case 0xe63b444c91f3400dULL:
    case 0xe728fb75f199cb17ULL:
    case 0xee0d5fb127011cc5ULL:
    case 0xef3b184ad0f39163ULL:
    case 0xefb32e653bc9aaf1ULL:
    case 0xefcb7220bb9eb398ULL:
    case 0xf09a1e4836ef708cULL:
    case 0xf15b4dc93d84723aULL:
    case 0xf1c0e9bbbeb42c59ULL:
    case 0xf21adfa8b60bdd70ULL:
    case 0xf24aeeea5a03cdf1ULL:
    case 0xf879420ae2b69c0aULL:
    case 0xf8fb79d5f16bad9fULL:
    case 0xf97880ef950da758ULL:
    case 0xfd9e9587099a8c76ULL:
    case 0xfed3de8b99e058d7ULL:
        return true;
    default: return false;
    }
}
inline bool portraits(uint64_t id) {
    static constexpr uint64_t ids[]={
        0x00ad8d5662a6e373ULL,
        0x0100c809ebb703faULL,
        0x0132ba3c728ceb29ULL,
        0x0191cc374fb8ae1cULL,
        0x019b7ae9431ba6f9ULL,
        0x01b845947a4b0a60ULL,
        0x01bfbaecfffd62f1ULL,
        0x01d3be385a9e8fdbULL,
        0x021a90d9552f3ed7ULL,
        0x0227a49cd7c75842ULL,
        0x025c8cee19856c22ULL,
        0x027cd2d35869aab0ULL,
        0x028fcba60ff60384ULL,
        0x029610d8b8fea6abULL,
        0x02c97e675f9e0070ULL,
        0x02fb339cbc3f46abULL,
        0x0333504cf075b51fULL,
        0x03a81ce1df12619bULL,
        0x03cefc3ab44377deULL,
        0x03d0a156ec223b43ULL,
        0x03e0686680b31a52ULL,
        0x0431ed6fafbfa7faULL,
        0x0470c861b14e17c6ULL,
        0x04a6712c37c37b09ULL,
        0x04a6ea2c1ea68102ULL,
        0x04d197df4a5a90d2ULL,
        0x04d6cf4463e90439ULL,
        0x0539264163d58156ULL,
        0x05a21bc13e662369ULL,
        0x05b038fad5c31843ULL,
        0x05d442ebf829b215ULL,
        0x060c12ef733f3db9ULL,
        0x06483789cff26e57ULL,
        0x0698e5c23ab499eeULL,
        0x06c7e4852b7a8064ULL,
        0x06cdf1725fe1fc67ULL,
        0x073d9ed662d0d1adULL,
        0x0748c408b9c16f42ULL,
        0x0767b4de78b7d95fULL,
        0x07fb3dc87c13e0cdULL,
        0x0806a3834236b0ffULL,
        0x0835853f5165bda3ULL,
        0x0847ec3df407769aULL,
        0x08669d9684268c26ULL,
        0x0897caf0448fc227ULL,
        0x092b5dae64cac9ebULL,
        0x0942727e92643430ULL,
        0x0974a708245f8010ULL,
        0x098c665476a18c88ULL,
        0x099fa892c3881218ULL,
        0x09b7ccc5eac295d8ULL,
        0x09cca236f9a79adcULL,
        0x09f80e9d0e456a3eULL,
        0x0a0dc2439eb8bed2ULL,
        0x0a4add5873748a45ULL,
        0x0a970f4ca4e39ae6ULL,
        0x0b08d9e6a7fc5b36ULL,
        0x0b360f7d4d6f65d9ULL,
        0x0b3c560b74442517ULL,
        0x0b9255d1cdb7247cULL,
        0x0b98eb083fa2b3a0ULL,
        0x0bf05392bbae72c1ULL,
        0x0c04b1d8e9ec295bULL,
        0x0c1c6f3f4ec8f77dULL,
        0x0c58e61a293b659bULL,
        0x0cb24288806744b9ULL,
        0x0cc76da62c637b3eULL,
        0x0d0558230086a875ULL,
        0x0d05b3d4e0abd392ULL,
        0x0d2dcfa258ee5d8fULL,
        0x0d67ddf78c661ed7ULL,
        0x0d88c40aebccb0eaULL,
        0x0e0070e84df74f68ULL,
        0x0e60423fbc066fdcULL,
        0x0eb48124723b4bcbULL,
        0x0ebc0fa67a07a735ULL,
        0x0ee08f257c3e9b8cULL,
        0x0f40d1d71f6bb406ULL,
        0x0f41a12c0bed432eULL,
        0x0fb1bbaaedeb186fULL,
        0x106752a0ac07176eULL,
        0x10fbe98d718557d7ULL,
        0x111a2481d2ae18a7ULL,
        0x114338282ad0b533ULL,
        0x119762b0870ae641ULL,
        0x11cf90a24e40b7b6ULL,
        0x1278300c204d4f26ULL,
        0x129ff6d7a1cc82dbULL,
        0x12d3c00fc1668054ULL,
        0x13619d3cf005805aULL,
        0x13c314997c48b1d8ULL,
        0x1402c5452288f51cULL,
        0x145573d1915341c1ULL,
        0x145f1b49434c4d46ULL,
        0x14b9a6798afbddf3ULL,
        0x158558745301c1e7ULL,
        0x1606ee1784a011d1ULL,
        0x1625656afc79a29eULL,
        0x16516b2dea647bfaULL,
        0x169ad876770e4fb1ULL,
        0x169c8524cf42927aULL,
        0x17565952a0eed327ULL,
        0x1762b86104551c53ULL,
        0x1783a2883027a1c1ULL,
        0x1880a8a72563261cULL,
        0x1885d93a5ebd6308ULL,
        0x18942aeff26103abULL,
        0x18d42bc7f3ecdfc3ULL,
        0x18ffe8cb2c0b9ec6ULL,
        0x191040719b39d668ULL,
        0x1939df1fe5eff092ULL,
        0x196bdf06fab3f204ULL,
        0x1a0fb41100086b0fULL,
        0x1a36b48c15b5ad26ULL,
        0x1a3b4bd4b82b25a1ULL,
        0x1a9ffe53635c0530ULL,
        0x1aab93166991d1bdULL,
        0x1ab03e556b2f43aeULL,
        0x1acf305d2adeeb61ULL,
        0x1ad3f4290df10160ULL,
        0x1ad6251ddf421fc1ULL,
        0x1b676d798037b9a8ULL,
        0x1ba35bf54a9715a0ULL,
        0x1bb016f25f322d1dULL,
        0x1bb10b657447f9a1ULL,
        0x1bbddcdfa7dff429ULL,
        0x1be65a29046a63f5ULL,
        0x1c22532d44165adeULL,
        0x1c83a3b13ac9d0e5ULL,
        0x1cac3c36728175a9ULL,
        0x1cbd0f8ccca21bbfULL,
        0x1d373f91eecf583aULL,
        0x1d599d4b0c88545aULL,
        0x1d9d706b61b90823ULL,
        0x1dde03cedf34fbb9ULL,
        0x1e09ee7eb036a297ULL,
        0x1e409dff5e6c4964ULL,
        0x1e4b9e72eb0e0369ULL,
        0x1e9d947bf6b9b884ULL,
        0x1ec475ced1debfe4ULL,
        0x1f41c908c2c228b9ULL,
        0x1f4676595a723c16ULL,
        0x1f5b3dd1c9251a66ULL,
        0x1f653aac2f296827ULL,
        0x1f7f7384b859b5f8ULL,
        0x203ede29919c2516ULL,
        0x207ba16aed1191eeULL,
        0x20911545490e898dULL,
        0x20a73da77a8649e5ULL,
        0x20e5cf1ba38cbfc7ULL,
        0x20f0b16e5529a23cULL,
        0x211491f2b23ff2d2ULL,
        0x212a04f213f6ccc2ULL,
        0x213b84072d2babe9ULL,
        0x213c2714a029b3cfULL,
        0x21744d671f2875b7ULL,
        0x218aadd55c96650dULL,
        0x21ac8fd80c565f23ULL,
        0x21e09642c8b9ab4aULL,
        0x21fd951adea2fcafULL,
        0x2213b0e66f4ea4caULL,
        0x22a0103729afe60aULL,
        0x22e46508fa551e96ULL,
        0x251be8051873e51cULL,
        0x25679822234629daULL,
        0x2600dfc7a3faa9d0ULL,
        0x265828fae7285e9eULL,
        0x269713810e4820f9ULL,
        0x269effbc1a8261f3ULL,
        0x27487467b5c3d684ULL,
        0x278e8704b2659c74ULL,
        0x2797d6ba5752ec25ULL,
        0x27c797306fe3b606ULL,
        0x27d5336d4a7fc785ULL,
        0x27e6d85916d71629ULL,
        0x27fed43139c876a3ULL,
        0x2820f4236672c678ULL,
        0x282144ec8ae50fe9ULL,
        0x287a1448a897cefbULL,
        0x28a16add014c7bb7ULL,
        0x2909e112771aae33ULL,
        0x2940ad2f76be3c8dULL,
        0x2980a7fa072e320cULL,
        0x29b716525c75da79ULL,
        0x29bdaca7a0518e45ULL,
        0x29d02fa28f704320ULL,
        0x29fde2c70f052871ULL,
        0x2a211c276bbd0460ULL,
        0x2a2fb517f49190b8ULL,
        0x2a541f20a894d1bdULL,
        0x2a9d86564e3316b9ULL,
        0x2ab9ee5ab2c0ee5eULL,
        0x2b1cf73e81a525b9ULL,
        0x2b48a30602b1b4c7ULL,
        0x2bada80fcad88c9aULL,
        0x2bb68e6a29b218d9ULL,
        0x2beb1f32797fe71bULL,
        0x2c225dbe7d45ae68ULL,
        0x2c90207f373380bbULL,
        0x2c9590c367df8662ULL,
        0x2cb74f05c432e0e3ULL,
        0x2cbaeb8b1fbf4e1fULL,
        0x2cc01fd1ccc14530ULL,
        0x2ce89341a0abe777ULL,
        0x2d76aa2b0c178e20ULL,
        0x2da03982f2dfbd4dULL,
        0x2e2020fd36837dc4ULL,
        0x2e4d0676b0845131ULL,
        0x2eb44b7cfd6c4dcaULL,
        0x2f1b134929ce7d35ULL,
        0x2f477b90b10141a5ULL,
        0x2f4ec36639e33f5bULL,
        0x2f79fe3381f6345dULL,
        0x2fbceb716c0912e2ULL,
        0x2fd81364e25dc2dfULL,
        0x2fe1b8d16be08103ULL,
        0x2ff623c39a78ba54ULL,
        0x306418e1161c7fa9ULL,
        0x306f8d490cab1f7aULL,
        0x30aed574d94e3592ULL,
        0x30f9e51126b2b307ULL,
        0x30fb69861fe1a3abULL,
        0x30fd0753724a79c9ULL,
        0x313c77195d64350dULL,
        0x31e37c5b5f3f29c6ULL,
        0x3223a558495a7b19ULL,
        0x3225a90e103d94cbULL,
        0x32278491c11388b0ULL,
        0x3280dfb85198a689ULL,
        0x333838261e50f9e5ULL,
        0x333f8ac7a86d6da4ULL,
        0x339e2db8278595d7ULL,
        0x344c820d410a5f80ULL,
        0x347c700c72e8144cULL,
        0x34d0be0e7a14a806ULL,
        0x34d47cacee51a80cULL,
        0x3541ba3233949472ULL,
        0x354bbf65b5262e9aULL,
        0x35538b4e19f650adULL,
        0x3567d4453a7b7234ULL,
        0x35fe99ff536fbc2cULL,
        0x3625b9514009f6feULL,
        0x36485bfbbe7eb942ULL,
        0x366b1fe9a59cc57aULL,
        0x3674aa45f668103bULL,
        0x36b6f051f4d9e6fcULL,
        0x36c307a2867f4f2aULL,
        0x36da2b86b7b75019ULL,
        0x36dedede4799517fULL,
        0x37d5adb6c520e878ULL,
        0x38865030e1dddef4ULL,
        0x38dfe33a230975feULL,
        0x38f61ec713192278ULL,
        0x391904cac3dae219ULL,
        0x3955cc4182714c33ULL,
        0x396eda0cc1d2fe78ULL,
        0x399a6757e28e047aULL,
        0x39b17fce9149ad6fULL,
        0x39ffe76d8ebcb1ebULL,
        0x3a068aad206806ebULL,
        0x3a221db72267c4acULL,
        0x3a664e52b06f4bc1ULL,
        0x3a7973599ba2c0d6ULL,
        0x3b26209d649e8d45ULL,
        0x3b956ceb893930d8ULL,
        0x3bc74d6f1dfd8b95ULL,
        0x3c2818078785518cULL,
        0x3c3854778662d052ULL,
        0x3c42c2279df41c11ULL,
        0x3c6d0fc75bcbf038ULL,
        0x3ca1c53266139f32ULL,
        0x3ce89420d7a98cdbULL,
        0x3d03763b4d25d1b0ULL,
        0x3df13a3120b10833ULL,
        0x3df20728d11bff43ULL,
        0x3e0e2a35b7788d1aULL,
        0x3e41997b00d4c338ULL,
        0x3e8d356fe9012c77ULL,
        0x3f1b3e4f1a65aac9ULL,
        0x3f63ef7d8ffa965eULL,
        0x4039d49ac94914ccULL,
        0x405615161ee1766bULL,
        0x40a1cddcde9560f6ULL,
        0x40f7504cefd1e8e3ULL,
        0x41028c673ad7a42dULL,
        0x410be6d8e60b1c70ULL,
        0x414c43afbdeb6b7bULL,
        0x4155b49e332eb03bULL,
        0x415d112b32df48e0ULL,
        0x4175f3b4fb61edfeULL,
        0x41bd54fb955396eaULL,
        0x4208d46266436d1dULL,
        0x425f1c8556bd491bULL,
        0x429e101db6243e09ULL,
        0x42f48b42ad8aff17ULL,
        0x4309d081b30e9a57ULL,
        0x432f70d268b299e4ULL,
        0x439a6e4d12e842b3ULL,
        0x44e2813838471de7ULL,
        0x44e2e1a7790d7cbeULL,
        0x453b934d13526659ULL,
        0x454048e176a9cd7cULL,
        0x45c93731ace0cd30ULL,
        0x45eebd571a506970ULL,
        0x4616f9445bf8e180ULL,
        0x4617d38a1115d3bbULL,
        0x461fe93c15814627ULL,
        0x469276c210a218c9ULL,
        0x4702dbdf9aec82efULL,
        0x479875c7f5421981ULL,
        0x47c2ce03a6781ee6ULL,
        0x47c3ab577e2c53d5ULL,
        0x47cad3718eff965cULL,
        0x485605ea91c1640aULL,
        0x4889225b109a7481ULL,
        0x48ac54d093cdafafULL,
        0x48bcb4c2d509ff15ULL,
        0x48c5e5bca0b56fe0ULL,
        0x48dd7d36759d5375ULL,
        0x4955baae90b51351ULL,
        0x49b242561b1a5dc5ULL,
        0x49b541da6c48f14cULL,
        0x49c9a3fe0d7a035aULL,
        0x49e998a0b63c21c6ULL,
        0x4a45c8f87cf392b5ULL,
        0x4a4a273985f49732ULL,
        0x4a7abaebb496348eULL,
        0x4aacd0f2324d4f61ULL,
        0x4ab706b7ee058fe5ULL,
        0x4b71dea3583beb4eULL,
        0x4c19425ac9ef0ad9ULL,
        0x4ca1682b72be16c9ULL,
        0x4d7522693b2c8251ULL,
        0x4d7e2db61cda2de3ULL,
        0x4d7fe841ec62ce2cULL,
        0x4db2643101d782c8ULL,
        0x4db9e4d002a8f314ULL,
        0x4dd3eb9b876c7d3aULL,
        0x4e47a38960cb94d3ULL,
        0x4e72a6268079a037ULL,
        0x4e868535632c3bbdULL,
        0x4e8a9ea4f09e88ccULL,
        0x4f553905579ba38aULL,
        0x4f6229aae1df2eb2ULL,
        0x4f79ad6ba8388799ULL,
        0x4f99c2560c18e4adULL,
        0x4ff7c9840dbf2142ULL,
        0x4ff862359b473964ULL,
        0x5016f4ebcfae0613ULL,
        0x5022e014602ed960ULL,
        0x514ee53d87f02690ULL,
        0x51719cec029714a7ULL,
        0x51a45b7b685d5ba7ULL,
        0x51a632b62386dee6ULL,
        0x51b8e70b99e94e20ULL,
        0x51d9f43029ccfbdfULL,
        0x51de4f3c74423637ULL,
        0x52586441aebbb1e5ULL,
        0x527cfaf6c778564dULL,
        0x52b6544282889249ULL,
        0x52c0b24be4dec4d3ULL,
        0x5377608ed31a6791ULL,
        0x53c32c6c24713dfbULL,
        0x53e3931cc599f485ULL,
        0x545bdd582cc28f65ULL,
        0x545f70df26b4b7c5ULL,
        0x54d13f63e6a920cbULL,
        0x54f0953cd31945deULL,
        0x5518853c55d30c65ULL,
        0x556ff15c20830f5aULL,
        0x558032a53e92c61dULL,
        0x55cf628466c311caULL,
        0x55e8537b4f920dc6ULL,
        0x55fa91d4cc63b9e8ULL,
        0x56821e8bc2785e14ULL,
        0x569d22e4fea86de9ULL,
        0x5771898ea36b43e0ULL,
        0x57a25c6d43daeed7ULL,
        0x57c41316949aaa00ULL,
        0x57f9598854a5418cULL,
        0x582311238205395bULL,
        0x5838a02e45d17c17ULL,
        0x58643a671577d9feULL,
        0x58a9b35b7d9b9128ULL,
        0x58b2ac2c6b8e1854ULL,
        0x58bfe1b1da0ce51aULL,
        0x59569fadf9906a7dULL,
        0x5970b506d154362dULL,
        0x59a8f8c1220c56f5ULL,
        0x59c68b54d54a906eULL,
        0x59eeb0cfbce634d8ULL,
        0x5a07d803e99ed1c2ULL,
        0x5a1c68061a0d7a2aULL,
        0x5a92feeb2f84cdd7ULL,
        0x5a9a4d2498f56728ULL,
        0x5ad1b0b83ef6d92eULL,
        0x5ad889203b061edeULL,
        0x5ad9f2637565d389ULL,
        0x5ae8ae99d220b32fULL,
        0x5b136a0bdcd6564cULL,
        0x5b5e1c8e85f76b98ULL,
        0x5b7a400b473b85daULL,
        0x5b8976b359c997bbULL,
        0x5bafeeba39534e2aULL,
        0x5bbf4a3d1b8b76e0ULL,
        0x5bf2daf16f670bb9ULL,
        0x5c02a1fe4cdb6a9dULL,
        0x5c17d8e108408075ULL,
        0x5c5ac35e9f7a95e1ULL,
        0x5c5d48d9e8c91e47ULL,
        0x5c61085adc2a5af0ULL,
        0x5c78ddc2410d595aULL,
        0x5d4e90a9441f7c74ULL,
        0x5d5e8258726266a5ULL,
        0x5db9d71960404969ULL,
        0x5dbe8841ba7874a7ULL,
        0x5e0a8fa63eea805aULL,
        0x5e8f826e349fdd2aULL,
        0x5ed50bb31a4f989bULL,
        0x5ee80aed033bfc30ULL,
        0x5fb96f1248a1734aULL,
        0x5fc0dbecfd93658bULL,
        0x5fc69e3cc2e5373fULL,
        0x5fe4083213fc91c3ULL,
        0x6031062ce19d9ac6ULL,
        0x6048744e4b8622f5ULL,
        0x6049a908f82702d5ULL,
        0x60918bb55109f4ecULL,
        0x60d8df76a40c2077ULL,
        0x6126181fe0c7b4c5ULL,
        0x61352b6cff9202ebULL,
        0x616473ad67287161ULL,
        0x61cc365e8ffea252ULL,
        0x62059e6641d2dd46ULL,
        0x624d53bb6a6facceULL,
        0x6298c0878a6ac732ULL,
        0x62ca351bcf3ff92fULL,
        0x62e6aa8f80b352eaULL,
        0x62f9f35e658daf75ULL,
        0x63218a5238c0ce08ULL,
        0x6322731e6ca36ca3ULL,
        0x634b73ce78cd666eULL,
        0x635232f72a4a88b8ULL,
        0x63e37f104bb0b5a9ULL,
        0x646c042a1aef228fULL,
        0x6499a499d0a89d6dULL,
        0x653b7dbd1241f872ULL,
        0x654d1ce64af88b8aULL,
        0x6565a54e3425fe30ULL,
        0x65b951b99164aaf7ULL,
        0x661a421d63a2d102ULL,
        0x6627d1532411b913ULL,
        0x6628675b0f1df8d6ULL,
        0x66a2bf0bd1757453ULL,
        0x66a4e6f16db92d58ULL,
        0x66f731c88b9bff52ULL,
        0x67219a2c0574e043ULL,
        0x675239f5562f04bbULL,
        0x6787d620044014dfULL,
        0x67d1f01330929ce0ULL,
        0x67dc79ca98e389a6ULL,
        0x67e7a9428d957231ULL,
        0x6864af4fc91b54f8ULL,
        0x68a7b4a1cfa98caeULL,
        0x68c2c11368265038ULL,
        0x68c8005950f37115ULL,
        0x68d6bd2027c49e5aULL,
        0x69227dcd8dc9bdbcULL,
        0x69327c84cc3fcff5ULL,
        0x6966ae92f16f0e6eULL,
        0x69701302c4050236ULL,
        0x6984d5a5aaffb65bULL,
        0x6992d9e7cd134daaULL,
        0x69989721b8463bd7ULL,
        0x69f197aefd3cfb23ULL,
        0x69f20e2d5490bc01ULL,
        0x6a78d8a8406e3850ULL,
        0x6aa2c5139effbfa7ULL,
        0x6b0480cde93fd680ULL,
        0x6b4ac72dc7ac5597ULL,
        0x6b9f98bb5e1a4d80ULL,
        0x6ba3deed790948c0ULL,
        0x6bfe0f18f6bacc26ULL,
        0x6c0860c23d3595c0ULL,
        0x6c1d2922600716fdULL,
        0x6c24de73adf78982ULL,
        0x6c3f1bc4e1041fb2ULL,
        0x6c8ecd42b7122a3eULL,
        0x6ca20eb042aa141aULL,
        0x6cf406ffe70e696eULL,
        0x6cf464f210ee4501ULL,
        0x6cf8fe6cab45bcfaULL,
        0x6d0bb99847bc856cULL,
        0x6d256abfb70a54edULL,
        0x6d2b8829cb28fbdeULL,
        0x6d2e1025bdd4ee5eULL,
        0x6d305176c32f7cb6ULL,
        0x6d332945462159abULL,
        0x6e7bbeaa99353821ULL,
        0x6e9a719975b25367ULL,
        0x6ee9d4318d6637b7ULL,
        0x6ef9e454833c87f9ULL,
        0x6f5cc634478abf5bULL,
        0x6fa1d31a536c52e4ULL,
        0x6fb26e9ab8667f0dULL,
        0x6fce3335c92f022eULL,
        0x70df8904c749fb93ULL,
        0x7149d504001547efULL,
        0x7204d864ff9d2d20ULL,
        0x72140ef895f1fd70ULL,
        0x721aff36b00a5a54ULL,
        0x722b6e08edf4032dULL,
        0x72ba188816cd3b38ULL,
        0x72d433a8163dc4cdULL,
        0x73bc5170a9b9e284ULL,
        0x746120d7229fe60dULL,
        0x75234def1e7c32aeULL,
        0x753e852a553078f4ULL,
        0x755b5ef66b51bd3fULL,
        0x75d395da1c8b7ff9ULL,
        0x76851571d2b8df87ULL,
        0x76ce130c03582565ULL,
        0x76d1a422f3591dbeULL,
        0x77496fc7fbdbcee0ULL,
        0x775be76cdd5ab63fULL,
        0x778ace077250f99dULL,
        0x77975794cde92432ULL,
        0x77b456dfd8c1f395ULL,
        0x77d3117ceccc6566ULL,
        0x78126fbee6088dd0ULL,
        0x788592b84ef0ad39ULL,
        0x78c208133bca620cULL,
        0x7906d5bc788ab18cULL,
        0x7949df382f0279ffULL,
        0x7973ebf1750356daULL,
        0x79ae662b1b972ca9ULL,
        0x7a1f083c72a62b6cULL,
        0x7a681cda5a820039ULL,
        0x7ac3a5bcdee0bd8aULL,
        0x7ad547e1547fca33ULL,
        0x7ae8faa13672d5eeULL,
        0x7b7ba4726843bb7cULL,
        0x7bfb7c7c29608325ULL,
        0x7bfd664b1a1795f7ULL,
        0x7c2bbd9c0714c1b8ULL,
        0x7c30315003db6a38ULL,
        0x7c3757186014c761ULL,
        0x7c78bc148bf55a32ULL,
        0x7c88f103b9610d86ULL,
        0x7ca7788ae52239abULL,
        0x7d6a8df40c8c2155ULL,
        0x7dd22d92a25fed2dULL,
        0x7dd649c784f11eb0ULL,
        0x7de339258d5d6c03ULL,
        0x7e2630619424b04dULL,
        0x7eaed78a3cadbf3eULL,
        0x7ed4b388f8f68ef0ULL,
        0x7ed74913d8321846ULL,
        0x7f1711fd384ea639ULL,
        0x7f654506b39453f0ULL,
        0x7fab228ea3705833ULL,
        0x7fbd85d5d431c20aULL,
        0x7feb7b8ae5587979ULL,
        0x8013d341a3e1df46ULL,
        0x80781537e3484c38ULL,
        0x80cce633f73d1a4bULL,
        0x814988953b156af0ULL,
        0x81aa7d38260d7f76ULL,
        0x81b9c19e800f4239ULL,
        0x81ee976ed1bb4e9eULL,
        0x81f6a69362e981f4ULL,
        0x820a8fe6a42ba21cULL,
        0x82a864782960f8c3ULL,
        0x82ae0bb55d7e8a53ULL,
        0x82dc1ece0116a095ULL,
        0x82e49c7fb08bf163ULL,
        0x830cd28a2ff7ec59ULL,
        0x835b2535e562faabULL,
        0x836377604b7607b6ULL,
        0x83ad994fe87b4d1eULL,
        0x83ce877f51d0fd95ULL,
        0x83f2d795999c018cULL,
        0x840824e2bd4d16c4ULL,
        0x841694329c0f30a1ULL,
        0x843275bdb7a01f62ULL,
        0x844873e8986a42f9ULL,
        0x8455beee7e528743ULL,
        0x846d409adbc7aa9dULL,
        0x84bbae7552f6d972ULL,
        0x8558e85e88bef6eeULL,
        0x8595bda156cedfe6ULL,
        0x86067d95edef638aULL,
        0x861eecd5a6323f4cULL,
        0x868ec31dd6bd7812ULL,
        0x8694d1ee791340baULL,
        0x86ad13a624d952e8ULL,
        0x86d88de5e28f1d70ULL,
        0x87a805e492e3e8a7ULL,
        0x87d01ba82095cd12ULL,
        0x886237ad25f54657ULL,
        0x88e6f7f91a44de89ULL,
        0x88e9d749c2a96d2fULL,
        0x88ebdfc248f279b6ULL,
        0x8902912f2524a36eULL,
        0x891e139e45355aaeULL,
        0x8932268fefdf2b94ULL,
        0x8a23ca69156dc785ULL,
        0x8a3c8db2156bd45eULL,
        0x8a7caefa9b4d62d1ULL,
        0x8a953b7ebba87777ULL,
        0x8a9a931f0c0f454dULL,
        0x8b392ade3e44e61aULL,
        0x8b6e3680f9768e07ULL,
        0x8bf0d116f6a6bc9aULL,
        0x8c0e519d389032b3ULL,
        0x8c4ed11234c1ddb0ULL,
        0x8c4f6eac571c89bcULL,
        0x8cbcede7f475ec85ULL,
        0x8cf5bf16e63bf2d6ULL,
        0x8d04162ca8a607aeULL,
        0x8d27a05452e2a3aeULL,
        0x8d2dd22031d1ef8eULL,
        0x8d8599bd544a1b36ULL,
        0x8e03ef81c25d7234ULL,
        0x8e123359238ca1e4ULL,
        0x8e9328ad629a4b55ULL,
        0x8edb85bcbb0b463eULL,
        0x8ee25df8a3a7bac4ULL,
        0x8f192c5504a79a4fULL,
        0x8fa0af8d3cfdd98dULL,
        0x8fbed6c4c96e2ec8ULL,
        0x8ffc707d96b6a4ceULL,
        0x901c21e3337ae29eULL,
        0x901e932cfad9c9f7ULL,
        0x90418ee23db44949ULL,
        0x9061b29cf83e1c65ULL,
        0x909ce51b23b98ef7ULL,
        0x90cc12c7f2126a1cULL,
        0x9120bd3ff06a00ffULL,
        0x916ed56aa786e4cbULL,
        0x91892771318d92edULL,
        0x919cda64fa39a5beULL,
        0x91a2470274389f50ULL,
        0x9211a07306d4967dULL,
        0x9218c2877379c433ULL,
        0x92912a1e248e0775ULL,
        0x9297a68a485fe984ULL,
        0x92c2902661a7c114ULL,
        0x92c547444a165953ULL,
        0x92c99f48361e2a8cULL,
        0x934853b63b6ba4ffULL,
        0x9355d5588683825eULL,
        0x94053a651b160b74ULL,
        0x94356db3614887a5ULL,
        0x943877db01405c34ULL,
        0x9441c574a5f24154ULL,
        0x94968d70b6f468f2ULL,
        0x94b990a5911e6336ULL,
        0x94f5e2eccdd32edaULL,
        0x9567818333a7ff9cULL,
        0x959f3c95eced7158ULL,
        0x95e64ce56ebf21d5ULL,
        0x964436011a01e2daULL,
        0x965a7a6c4d6870f2ULL,
        0x9667c6d334352ea6ULL,
        0x96dd5ba964883850ULL,
        0x970e96ba5a1cddb4ULL,
        0x9712906aa486d3f5ULL,
        0x9720217b33edd3f3ULL,
        0x972935428b5351c4ULL,
        0x9786d268a812d252ULL,
        0x97952ac8b1c4ab24ULL,
        0x97cfaa58110f3e65ULL,
        0x97e40d57feb292d7ULL,
        0x98364bc4369e6f91ULL,
        0x98e26b75b9ed04a7ULL,
        0x98f27558b38a4dddULL,
        0x993368a186f33ed9ULL,
        0x99865b82446cad15ULL,
        0x999209246654e09dULL,
        0x99da97f3fd645e19ULL,
        0x9a1d9d434668cf7bULL,
        0x9a4ea261b13c9918ULL,
        0x9a7831c994983c23ULL,
        0x9ae77827e56333afULL,
        0x9b0de55b5f18903dULL,
        0x9b0fe8a58436c3c7ULL,
        0x9b140d8041cf99e0ULL,
        0x9b241d82fc09c127ULL,
        0x9b30c6edfbb536edULL,
        0x9b5cf289a9e3aa4fULL,
        0x9b9924cd48df92fcULL,
        0x9bc2163cad64835dULL,
        0x9bc9886db356a5fdULL,
        0x9c2cd65bd09d8e64ULL,
        0x9c403819ae8c994cULL,
        0x9c44958c76c665efULL,
        0x9c6772e5b2c126c3ULL,
        0x9cdfaa5d7f487f87ULL,
        0x9cfcf9265ffae659ULL,
        0x9dac4c829bd288f9ULL,
        0x9de8f05cc5d98cd9ULL,
        0x9e7e092b03f73515ULL,
        0x9eb07b2d220301a1ULL,
        0x9ee3b08d4f8890cdULL,
        0x9f261b2154560c6cULL,
        0x9f5841d0f9eca47dULL,
        0xa01655d60172c0eeULL,
        0xa048e19eb4634a50ULL,
        0xa06fda33a2f601e4ULL,
        0xa08a1a67ac596d90ULL,
        0xa0c40252093ce5e9ULL,
        0xa1408db4eb3be583ULL,
        0xa14816ecfc4b3246ULL,
        0xa161d00c986d7964ULL,
        0xa169d15ffbcab0c7ULL,
        0xa1777c0323f98246ULL,
        0xa1b95cae45d4cbc9ULL,
        0xa1c233e182e4de0bULL,
        0xa1f1fdff30cc6459ULL,
        0xa2447485dd885e34ULL,
        0xa251d04f7d35fbcaULL,
        0xa2540c01a38595fbULL,
        0xa26dc0114d1db18dULL,
        0xa26edc4c305efda9ULL,
        0xa2b2caa383f49f82ULL,
        0xa2cf6b2c7874ba10ULL,
        0xa302fd19c098abf4ULL,
        0xa34397949f0f01f5ULL,
        0xa3573e2c39e650f8ULL,
        0xa35b36e606fea9bdULL,
        0xa36d6248f5654499ULL,
        0xa3f2af7e945f3583ULL,
        0xa445c2f4d7056a05ULL,
        0xa4bfc405d98dff30ULL,
        0xa4dc479297870b3dULL,
        0xa4e047cf6339e6f5ULL,
        0xa506c21cc41b1fd4ULL,
        0xa5784b29a6a7a56eULL,
        0xa58560e3bb3fe618ULL,
        0xa5ab0af799ffc307ULL,
        0xa5d591aab5904ed3ULL,
        0xa5fe38f5ece6aa25ULL,
        0xa633f79685732aa0ULL,
        0xa6603a4246971f7eULL,
        0xa6fe486c30ebdb72ULL,
        0xa779506f66bb02a8ULL,
        0xa81561e8aec60aa8ULL,
        0xa82f0cb0dbf197a7ULL,
        0xa8396fb04373b873ULL,
        0xa84c56b8d3c61e1fULL,
        0xa856ceefe2c04f37ULL,
        0xa87545d594107718ULL,
        0xa88255981da47be0ULL,
        0xa89cd8722a677ffbULL,
        0xa8ade1391db9556bULL,
        0xa8c7861e160bc09dULL,
        0xa8fa42b5e72fa62cULL,
        0xa95c6081045e9669ULL,
        0xa9887b2b56ff7ad0ULL,
        0xa9ffb43d8762bf77ULL,
        0xaa06fc39c3ecec69ULL,
        0xaa8ddc245f454304ULL,
        0xaad394f9d735c0a2ULL,
        0xac0793ada255b7f4ULL,
        0xac28f0709161d5d2ULL,
        0xacb07a38d0a29c39ULL,
        0xad41ab2e870fb3b0ULL,
        0xadab7a463f068d5fULL,
        0xaddf1b75f27789efULL,
        0xae3ad5bffe5af9e3ULL,
        0xae441ee26ba8fb07ULL,
        0xaee47565d303ccedULL,
        0xaefb8dff055e1cf1ULL,
        0xaf000a8f915aa0ddULL,
        0xaf52761f42a7be7dULL,
        0xaf9e20d847107c7cULL,
        0xafbf3773d3becdceULL,
        0xafe0c94c93343169ULL,
        0xb0c239d7da0dfdb3ULL,
        0xb16e8b14f16ca8cbULL,
        0xb18c5ca0b6a0e2adULL,
        0xb1c7f60e41e06ae5ULL,
        0xb1e4f4d69401db86ULL,
        0xb2305fbbc956081eULL,
        0xb246f54ac5db8e03ULL,
        0xb2a3253e4624ac5aULL,
        0xb2e10b6def8cc4c6ULL,
        0xb2e1e7f70218c4bdULL,
        0xb3158973646600c2ULL,
        0xb31d025caa02c209ULL,
        0xb3602c7f71c552e4ULL,
        0xb37dd00205c3f566ULL,
        0xb3e3128ff716947aULL,
        0xb3f4d6d42181554eULL,
        0xb43407220b5afcd8ULL,
        0xb4550dd85a5d4499ULL,
        0xb4ac37fcab133ed9ULL,
        0xb4c3423b8fb1f4feULL,
        0xb5255e736d0e6747ULL,
        0xb6b1623d64443192ULL,
        0xb72a4867079239f0ULL,
        0xb76dc9e0d8210cf0ULL,
        0xb8797252e32a1f25ULL,
        0xb8e4092ddc1dec57ULL,
        0xb906a22d8428d221ULL,
        0xb93c0c310585cf57ULL,
        0xb98d58d5f80978c1ULL,
        0xb99622f017b6130bULL,
        0xb9c3769c84404526ULL,
        0xba04fdd5a4cb0aaaULL,
        0xba0746ff24b3653bULL,
        0xba27da49d9883e53ULL,
        0xba6f3e12bddfb932ULL,
        0xbb024c53be6a0911ULL,
        0xbb2605c2ae703e49ULL,
        0xbb3f2dda7ea9af54ULL,
        0xbb4c429208b940b9ULL,
        0xbb6423782534e047ULL,
        0xbb79d9cb2ec914a8ULL,
        0xbb8f5c674d138471ULL,
        0xbbd99b910272300dULL,
        0xbc32daa21b3e5ea7ULL,
        0xbc3874c7c113420eULL,
        0xbc42c691e5bb5135ULL,
        0xbc5c7236fcdca27eULL,
        0xbc6fc8e949c3e73aULL,
        0xbc8fe6fed0c07614ULL,
        0xbd049d0b469e7018ULL,
        0xbd2867d26afd5f6eULL,
        0xbd56875181064103ULL,
        0xbd70eac7ac00cd14ULL,
        0xbd8333b6f0072debULL,
        0xbdc8b05fa56ab545ULL,
        0xbdf05a66cb6d6b5eULL,
        0xbdf49b23087cbc3aULL,
        0xbe17ef7f47a09773ULL,
        0xbeacdb1155110275ULL,
        0xbec775d9a702d4faULL,
        0xbed949c7f1e65cfdULL,
        0xbf229eabe9ab46abULL,
        0xbf4aa18a608752a8ULL,
        0xbfd6188fa1449026ULL,
        0xbfd9521ebdbd7bf8ULL,
        0xc0cecd01452cdd04ULL,
        0xc0dda0999a053d13ULL,
        0xc0efa24a29e668caULL,
        0xc1151dc9955500c6ULL,
        0xc1473e87de363415ULL,
        0xc16ea6bb7b42f270ULL,
        0xc1f23f1340f41ed5ULL,
        0xc249c969e0e3b944ULL,
        0xc25e34ecebbf9d70ULL,
        0xc29733bade04a61dULL,
        0xc2d7fccb05f33700ULL,
        0xc34d7200a9e1acd9ULL,
        0xc399329c6e4e4f07ULL,
        0xc3b76fe4369937daULL,
        0xc427e21638493abaULL,
        0xc47156487a2868dfULL,
        0xc495995d64989ca1ULL,
        0xc4c215f276d5dcc8ULL,
        0xc4d6032c0e044e22ULL,
        0xc4df7106c5aed0efULL,
        0xc53c8478f9308152ULL,
        0xc5469922683e2c21ULL,
        0xc579fbc45a063fbeULL,
        0xc5ade0ea96df5d53ULL,
        0xc5f1506414ee9b85ULL,
        0xc65b2b76ae6a977aULL,
        0xc65e6138996be751ULL,
        0xc681e67b72db6a5bULL,
        0xc6c0c36a7e0be856ULL,
        0xc6d3f106300b9a7bULL,
        0xc6f5a66e48f17805ULL,
        0xc70d6e2264f877f5ULL,
        0xc747b2e471ee9ea8ULL,
        0xc7a5e0b93d2c544bULL,
        0xc7a6a7be7a3967a5ULL,
        0xc7a78a2242e05da0ULL,
        0xc83aa0571772658dULL,
        0xc8860a92f57df204ULL,
        0xc892833af1d49842ULL,
        0xc8b5360466239bceULL,
        0xc90b7806de3c5f6aULL,
        0xc9b9eddac788bffbULL,
        0xca730feafb8cc4afULL,
        0xcb13f3a101814da0ULL,
        0xcb4f9dea2bafd3e5ULL,
        0xcbdc27b6cbb070f7ULL,
        0xcc0c123687dfc455ULL,
        0xcc3cd7e02903dc33ULL,
        0xcc636c0589823585ULL,
        0xcc65fb79e16c6fefULL,
        0xcc79728aa7d0191bULL,
        0xcd61759289313887ULL,
        0xcd92b252880b2d75ULL,
        0xcdbf71647a919855ULL,
        0xce27f3139afac696ULL,
        0xce492b191c00167eULL,
        0xce77ea80ca464266ULL,
        0xcef5effb77f05f84ULL,
        0xcf200110f804207bULL,
        0xcffa34a1a34b3653ULL,
        0xd01d35457b8940dcULL,
        0xd029e8e46cc84912ULL,
        0xd04c1d30bbadafd6ULL,
        0xd069c20bacd05523ULL,
        0xd0716b6377508adbULL,
        0xd1247345cc36cccdULL,
        0xd143f96c1d9bc7faULL,
        0xd16d9607ae293836ULL,
        0xd16f644952d63b8eULL,
        0xd2406c361534f96dULL,
        0xd28c62f962d31256ULL,
        0xd3118b29a480c2a3ULL,
        0xd31b050a7f2cb710ULL,
        0xd3c867e22051cb01ULL,
        0xd446780b4df0bdcbULL,
        0xd48c6b9538a07945ULL,
        0xd4a0c1e4efcd63f3ULL,
        0xd4adb90fab6ed1dfULL,
        0xd4bc6132aa2f89cbULL,
        0xd4d6e6b59b8eaed9ULL,
        0xd4fb33b915f33db6ULL,
        0xd50c747aaf867a1fULL,
        0xd51d6fe044574cd4ULL,
        0xd5fbd3dc1ecbc256ULL,
        0xd6d8a3291e1a6498ULL,
        0xd702ec68fd49b7baULL,
        0xd7092ac3b5581509ULL,
        0xd7219899849a31baULL,
        0xd79e595e71a59647ULL,
        0xd7dafa7887b5b616ULL,
        0xd859a38af20b3ecbULL,
        0xd8a1afebc88c8938ULL,
        0xd8b4bd6db8bad806ULL,
        0xd8c66865e769e10dULL,
        0xd8e76a314df2aeb1ULL,
        0xd96a544db63781a8ULL,
        0xd9d93b781b39ef2fULL,
        0xda1f23f8d704cc40ULL,
        0xda7b03c10e051f47ULL,
        0xdacd799ecf2a4fb7ULL,
        0xdb158f549b578a5dULL,
        0xdb70f59e27c6c858ULL,
        0xdbd48a7de4585be5ULL,
        0xdbddd0b0318a86bdULL,
        0xdc97500044def354ULL,
        0xdcb2af001c8b0dabULL,
        0xdcf21d021ac1da95ULL,
        0xdd12e0cf048c339bULL,
        0xdd1afcae4c9236eeULL,
        0xdd58f32534ce4cc6ULL,
        0xdd81bc6ebc51d133ULL,
        0xddc2c4faf60479cbULL,
        0xddd626a689ef0919ULL,
        0xde068d5ceb7994cdULL,
        0xde24c26b5e1a7048ULL,
        0xde4bda6d3984d9cbULL,
        0xdf06b93b4e36b33dULL,
        0xdf60aef7ee5f504dULL,
        0xdfaf9fb0405295b6ULL,
        0xdfbba4e4764f31e8ULL,
        0xdfe0e0c651514bc0ULL,
        0xe06f7b8308afb9a5ULL,
        0xe083bfd13fc263e4ULL,
        0xe08dfe04d8415844ULL,
        0xe0a9b9c33691c8a0ULL,
        0xe0cb42021efe193aULL,
        0xe0ce79981ffa6f1aULL,
        0xe0f34aa998c9a275ULL,
        0xe13231961918c125ULL,
        0xe13243d410dff173ULL,
        0xe188f52519dbec66ULL,
        0xe1d12e38f4e64cecULL,
        0xe26312039fcc5b11ULL,
        0xe271cb0e256fce84ULL,
        0xe2e0e8169ac40b5dULL,
        0xe3875475bc947221ULL,
        0xe392e4efe225472fULL,
        0xe3c74525a3851676ULL,
        0xe3f25cd4b5adbe90ULL,
        0xe40a25973a68c4e3ULL,
        0xe42b2713aff4cd04ULL,
        0xe5e7dd34e9b598faULL,
        0xe5f282806c6ac8b0ULL,
        0xe6246265b71fc68dULL,
        0xe67949aaa9e90a5aULL,
        0xe6840c3bb083ef5fULL,
        0xe68471e8fa20c568ULL,
        0xe6dcfbaf4ee9c4a0ULL,
        0xe75969d85f85a93aULL,
        0xe79d9700266010fbULL,
        0xe83491ba252a8006ULL,
        0xe8c7478b917c1837ULL,
        0xe90b1fe18159f010ULL,
        0xe9458c96d712ebbbULL,
        0xe9c83b0c6089a467ULL,
        0xe9fc7a98de8f5cd7ULL,
        0xea115e1db11e5ce3ULL,
        0xea1b6f259c43e425ULL,
        0xea21ab139ed62f6dULL,
        0xeaa683997b231fb2ULL,
        0xeaf27412310f9cbfULL,
        0xeb1229f8396d3b28ULL,
        0xeb459ee9d146e852ULL,
        0xeb60e94ccf721300ULL,
        0xeb695b487863ec0aULL,
        0xeb9423784f6683fdULL,
        0xebd28ffc2d827993ULL,
        0xec14888fc06f909dULL,
        0xed8fde9f1bb303c9ULL,
        0xeddcdc895f61a96fULL,
        0xede77d7a9907d9aeULL,
        0xee0c025e98fe78caULL,
        0xee205d98fcc0431fULL,
        0xee9a1429dc16e2c3ULL,
        0xef2512514cec5f83ULL,
        0xef683d7f2db8a4e0ULL,
        0xf04faab174182b68ULL,
        0xf087c420f49f8018ULL,
        0xf08b86ea663b1495ULL,
        0xf09a5760c715c3bcULL,
        0xf0c1bc851d4b988bULL,
        0xf0dea56509e4eeddULL,
        0xf1562505383e7fe7ULL,
        0xf15e770e9aebd625ULL,
        0xf17dc332f8f741aaULL,
        0xf19af412617846f1ULL,
        0xf1a811089b98b7b4ULL,
        0xf1db4d5c71be77b0ULL,
        0xf1ddcf5af5793931ULL,
        0xf293807cacd907cbULL,
        0xf303701e0cda3b85ULL,
        0xf31e0869a14c3ca6ULL,
        0xf33ccdb6e605b69cULL,
        0xf350bcdac560d44bULL,
        0xf38c7fb94cafce6bULL,
        0xf38ff37c298446cfULL,
        0xf3e7f70b55297771ULL,
        0xf3ee55e2dc577994ULL,
        0xf403f35704f26cceULL,
        0xf487e506dc44543bULL,
        0xf4eb09e3f5662ee6ULL,
        0xf54d8fdca9f6ed15ULL,
        0xf5ce37c67d230c84ULL,
        0xf5fb876b24a6430aULL,
        0xf6259cc651647b30ULL,
        0xf6292928e3c72ff5ULL,
        0xf629d5b2400108c8ULL,
        0xf6ab2e6e9f44fba2ULL,
        0xf6dbbbf8f5f3ef26ULL,
        0xf7209ee720c276d2ULL,
        0xf72a2f77c9b1a6b3ULL,
        0xf7660b5b19a044adULL,
        0xf829a3310c6de610ULL,
        0xf8e1f0e26637c1d9ULL,
        0xf95c5bd47579cc90ULL,
        0xf9a1480e091560bcULL,
        0xfa0dd3b663ea98f5ULL,
        0xfa4042716073e979ULL,
        0xfa4731cb88c7bd74ULL,
        0xfaacd973dd57c1fcULL,
        0xfaddd63c9b01452aULL,
        0xfae290aeb68de105ULL,
        0xfaf6ffcac51438f5ULL,
        0xfb1b73cb065c2c52ULL,
        0xfb3252bfe530fe82ULL,
        0xfb36a52101d6304fULL,
        0xfb6c8009bfd8bae2ULL,
        0xfb9e1b2d4b6104e8ULL,
        0xfc182ee73779daebULL,
        0xfc1f14999652610cULL,
        0xfc5ca108eb18e909ULL,
        0xfc6e0331745844b4ULL,
        0xfcec706530ab4e73ULL,
        0xfd13c9ac9fd93f83ULL,
        0xfd77097a9fb6e4f4ULL,
        0xfd869f6a548c28fbULL,
        0xfdee1bd82e2ad1a7ULL,
        0xfe021f5aa5772be7ULL,
        0xfe250443c3f07c61ULL,
        0xfe997140c653c247ULL,
        0xfededce7a10fbcf5ULL,
        0xfeee5903f53b0674ULL,
        0xfef254872bdf220dULL,
        0xff3a8042d268acb3ULL,
        0xff50349e6296822fULL,
        0xff5f9e3913afcd1fULL,
        0xffc91cc2b685a56eULL,
        0xffd768efd79148baULL,
    };
    return std::binary_search(ids,ids+sizeof(ids)/sizeof(ids[0]),id);
}
} // namespace map_atlas
