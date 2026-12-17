import type {Pose} from "./api";

// 512px E4 atlas exports; occupied bounds measured at alpha > 32/255.
// The ground point is visually selected at the support foot (defeated: kneeling body).
export const bossGeometry:Record<Pose,{bounds:[number,number,number,number];ground:[number,number]}> = {
 idle:{bounds:[71,15,386,503],ground:[265,498]},
 warning:{bounds:[51,15,424,505],ground:[262,500]},
 attack:{bounds:[37,19,468,494],ground:[275,489]},
 hurt:{bounds:[35,11,466,503],ground:[253,498]},
 defend:{bounds:[71,15,404,501],ground:[267,496]},
 defeated:{bounds:[17,79,498,463],ground:[260,444]},
};
