internal static partial class Inferno {
  static Patch[] ForEdition(int n) {
    switch(n) {
      case 0: return new Patch[] {
        new Patch("yw_a.fa","common",5765904L,1808973332L,1818200624L,"b0d994f70482425c71ab99cfdbb60888b15ce66e4dd32b594197b4a82be3bdce","2b9fefd464d1ad30ea7f398bb11387aca8cbeda39789b90a663cd9e514891037"),
        new Patch("yw_lg_en.fa","en",1814739248L,189018504L,190033904L,"e2353509d3a81ae80b2e5e7e1aa96255453f10dc9ff0c1134beb97ec758076fb","e0d2f37388adffcb9914ad6071242b708548c653a7c42bc24049bf53a3e105bf"),
      };
      case 1: return new Patch[] {
        new Patch("yw_a.fa","common",5765904L,1808973332L,1818200624L,"b0d994f70482425c71ab99cfdbb60888b15ce66e4dd32b594197b4a82be3bdce","2b9fefd464d1ad30ea7f398bb11387aca8cbeda39789b90a663cd9e514891037"),
        new Patch("yw_lg_fr.fa","fr",1814739248L,190350504L,191378764L,"23aac256f417a6cf1d75ef81b482c0032a5b3dd8f55a91222d65335165eaad9a","055aa7e593ce4b8d7f53cb4fecee4e67632e1c605d3f26bdb1357ff2dcda1e80"),
      };
      case 2: return new Patch[] {
        new Patch("yw_a.fa","common",5765904L,1808973332L,1818200624L,"b0d994f70482425c71ab99cfdbb60888b15ce66e4dd32b594197b4a82be3bdce","2b9fefd464d1ad30ea7f398bb11387aca8cbeda39789b90a663cd9e514891037"),
        new Patch("yw_lg_de.fa","de",1814739248L,190621784L,191643812L,"663109b7434c8b6f163b3f60c83f50f493c6261a3c416696a6da81245ba3478b","7bb0bbaa661ca6504acb65b2b19ef7d6601e2056980739da64edef282d5e995a"),
      };
      case 3: return new Patch[] {
        new Patch("yw_a.fa","common",5765904L,1808973332L,1818200624L,"b0d994f70482425c71ab99cfdbb60888b15ce66e4dd32b594197b4a82be3bdce","2b9fefd464d1ad30ea7f398bb11387aca8cbeda39789b90a663cd9e514891037"),
        new Patch("yw_lg_it.fa","it",1814739248L,189711620L,190731532L,"7e142f0024e2d1dec2f08f1f743c3305e46dd60b7be3a31c28ea54fd7782403b","e6160680c15395df4465af818a2c4247d007778adbacdf2ad85b0b04c1043ae3"),
      };
      case 4: return new Patch[] {
        new Patch("yw_a.fa","common",5765904L,1808973332L,1818200624L,"b0d994f70482425c71ab99cfdbb60888b15ce66e4dd32b594197b4a82be3bdce","2b9fefd464d1ad30ea7f398bb11387aca8cbeda39789b90a663cd9e514891037"),
        new Patch("yw_lg_es.fa","es",1814739248L,189859220L,190880104L,"4308d5462e6665c7f998b6b4ffa47e144912bb7df02e21d67288c7383d7940c7","222a5ca7062c5b0d819645e4d4daa8cb4be59b9391df7b016a220bede1bb25a4"),
      };
      default: throw new System.ArgumentOutOfRangeException("n");
    }
  }
}
