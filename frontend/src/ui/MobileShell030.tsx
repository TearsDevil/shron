import {setStorage630Intent} from "./storage630Intent";
import {contentAsset147} from "../art/contentAssets147";
import {signalWisdom266} from "./Wisdom266";
import {roadVitals227} from "./vitals227";
import {roadAmbient227,homeAmbient227} from "../audio/context227";
import {roomWalkDuration227} from "../combat061/elderWalk227";
import {RECOVERY_REFRESH223,admitsClock223,advanceClock223,currentRequest223,projectionClock223,requestStamp223,type ProjectionClock223,type SelfVitals223} from "../store/snapshot223";
import {SanctumPanel194,type SanctumState194,type SanctumPanelMode194} from "./Sanctum194";
import {HerbalistPanel176,type HerbalistState176,type FloorPanel176,type FloorStationId176} from "./Herbalist176";
import {SmelteryPanel174,type SmelteryState174,type FloorPanel174,type FloorStationId174} from "./Smeltery174";
import {ButcheryPanel172,type ButcheryState172,type FloorPanel172,type FloorStationId172} from "./Butchery172";
import {markedReturn163,markReturn163,DecisionResult163} from "./DecisionResult163";
import {EnergyIcon220} from "./Art220";
import {HomeAdvice161,dismissAdvice161,openCurrentHomeAdvice161,readyAdviceAtHome161,rememberAdvice161,useBattleAdvice161} from "./BattleAdvice161";
import {homeAdvice161} from "./battleAdviceModel161";
import {isCoopOpen157,useCoop157} from "../coop157/session";
import {openGearPrep160,type GearWarning160} from "./gearPrepIntent160";
import {refreshCoop156,useCoop156,isCoopOpen156} from "../coop156/session";
import {SparksHud} from "../sparks153/SparksHud";
import {publishSparks153} from "../sparks153/projection";
import type {SparksState153} from "../sparks153/model";
import {exchange143,fighting143,type Exchange143} from "../combat061/firstSkirmishModel143";
import {readGuide142,writeGuide142} from "./firstSteps142";
import "../styles/first-steps142.css";
import {Goal141} from "./Goal141";
import {NavigationArt217} from "./NavigationArt217";
import {Action681,ActionRail702,Frame681,Plate681,RailEntry702} from "./gameKit681/GameKit681";
import {TutorialKit702} from "./TutorialKit702";
import "./earlyJourney702.css";
import {requestCampaign171} from "./campaignIntent171";
import {RecipeGoal160} from "./RecipeTracking160";
import {publishAdmission160,useTrackingProgress160} from "../workshop160/tracking";
import {objective141,campaignObjective171,type Campaign171} from "./objective141";
import {confirmedDeparture137,confirmsDeparture137,isDeparture137,markTravel137} from "../lifecycle/departure137";
import {isForeground136,subscribeForeground136,useForeground136} from "../lifecycle/foreground136";
import {WorldBadge130} from "../world130/WorldBadge130";
import {useWorld130} from "../world130/useWorld130";
import {residentWeather130,partLabel130,type Conditions130} from "../world130/conditions";
import {remark} from "../narrative129/engine";
import {excursionMoment} from "../narrative129/context";
import {ArtTrailIcon,TravelIcon,travelVerb} from "./TrailIcon095";
import {Skirmish098} from "./Skirmish098";
import {GameButton} from "./GameUi096";
import {publishChronicle097,requestRecords141,type ChronicleProjection097} from "./chronicle097Data";
import {openWatch093,openEquipment093,openNeeds170} from "./modalIntent128";
import {readHunt,type HuntRegion,type HuntSnapshot} from "../hunt087/api";
import {RecentJourneyStage148,JourneyStage,edgeLand,warmFirstTrail230} from "./Travel081";
import {roomArt217Enabled} from "../game/sceneArt217";
import {warmBag148} from "./loadBag148";
import {Journey094,type JourneyEdge as Edge} from "./Journey094";
import {validAdventureArt165} from "./AdventureArt165";
import {JourneyReading153} from "./JourneyReading153";
import {HeroCreation,warmCreation230,clearHeroDraft224,type HeroDraft,type HeroPreset,type HeroOrigin} from "./HeroCreation";
import {RescuePrologue224,HearthBeat225,PRIVATE_PROLOGUE225,type HearthKind225,type RescueIntro224} from "./RescuePrologue224";
import {VoicePoint,PortraitDialog} from "../voices072/VoicePoint";
import {NpcDialogue681} from "./NpcDialogue681";
import {FirstWorkbenchWindow220,type CraftProjection224} from "./FirstWorkbenchLesson220";
import {rememberWorkbenchLesson220} from "../workshop160/presentation220";
import {Talk} from "./Talk";
import {MireConversation,mireOutcomes,type Mire} from "./MireQuest";
import {MireClueIcon,mireEncounterArt} from "./MireArt";
import {BedRestModal,type BedRestState} from "./BedRestModal";
import {ExpeditionReturnModal,type ReturnSummary} from "./ExpeditionReturnModal";
import { gearNeed, routeRequirements141, type Region } from "./ExpeditionMap";
import {regularMapDiscovered220,trailMapDiscovered220} from "./worldDiscovery220";
import { createPortal } from "react-dom";
import type { MapAction,MapDestination } from "./LivingWorldMap078";
import {roadDurations065} from "./roadDurations065";
import {knownJourneyStops163,routeArt163,type JourneyMap163} from "./journeyMap163";
import { world093Routes,world093Trails,world093TrailLoot,world093StoryArt } from "./world093Catalog";
import {listen,scene,cue} from "../audio/mixer";
import {SoundSettings} from "../audio/Settings";
import { Goods, Gauge } from "./Artwork";
import {flushSync} from "react-dom";
import React,{lazy,Suspense,useEffect,useRef,useState} from "react";
const RoadCard431=lazy(()=>import("../card405/RoadCard431"));
import {acceptedCardFeedback708,type CardFeedback708} from "../card405/feedback708";
import {ambientFrame708} from "../card405/ambientArt708";
import "../card405/feedback708.css";
import { request,gameApi } from "../api/client";
import { useGameStore } from "../store/useGameStore";
import { art,followRoute,LivingWorldStage,resident124Art,type Resident124Id,type Point } from "../game/LivingWorldStage";
import "../styles/hearth.css";
import "../fate201/nav201.css";
import {FreePoints230} from "../fate201/Progress230";
import "../styles/expedition-panels.css";
import "../styles/expedition-art.css";
import {Buffy245Window,useBuffyPoseRefresh245} from "./Buffy245";
import type {BuffyOffer245} from "../game/buffy245Model";

// These commands change space/position only. Their confirmed story response
// is enough to show the next panel; real rest, return and grants still sync.
const cabinNavigation=new Set(["storage648:enter","storage648:exit","storage648:bench","storage648:chest","walk","door","chest","stove","bench","bed_open","down","up","down2","up2","floor172:mark","floor172:inspect","floor172:chest","floor172:station:table172","floor172:station:vat172","floor172:station:drying172","down3","up3","floor174:inspect","floor174:station:forge174","floor174:station:anvil174","floor174:station:grind174","floor174:chest","down4","up4","floor176:inspect","floor176:station:healer","floor176:station:shelf","floor176:station:cauldron","floor176:station:ledger","floor176:chest","down5","up5","floor194:inspect","floor194:altar"]);

import {MireEntry,warmMireStory} from "../mire063/MireEntry";

import {warmWorldGround} from "./world082Ground";

const loadWorldMap=()=>import("./LivingWorldMap078");
const LivingWorldMap=lazy(loadWorldMap);
const ParkedWorldMap=React.memo(
  (props:React.ComponentProps<typeof LivingWorldMap>)=><LivingWorldMap {...props}/>,
  (old,next)=>old.visible===false&&next.visible===false&&old.token===next.token,
);
type IdleWindow=Window & {requestIdleCallback?:(callback:()=>void,options:{timeout:number})=>number;cancelIdleCallback?:(id:number)=>void};
function scheduleMapWarm(){
 const nav=navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string};deviceMemory?:number};
 if(nav.connection?.saveData||/2g/.test(nav.connection?.effectiveType??"")||(nav.hardwareConcurrency||4)<4||(nav.deviceMemory??4)<3)return;
 if(!isForeground136())return;
 const win=window as IdleWindow;
 let cancelled=false,id:number|undefined,stopWarm:(()=>void)|undefined;
 const warm=()=>{
  if(cancelled||!isForeground136())return;
  stopWarm=warmWorldGround();
 };
 // Leave the first paint/interaction alone; Safari lacks requestIdleCallback on older clients.
 const timer=window.setTimeout(()=>{if(win.requestIdleCallback)id=win.requestIdleCallback(warm,{timeout:5000});else warm();},2600);
 return()=>{cancelled=true;stopWarm?.();window.clearTimeout(timer);if(id!==undefined)win.cancelIdleCallback?.(id);};
}
const FirstSkirmish=lazy(()=>import("../combat061/FirstSkirmish143").then(m=>({default:m.FirstSkirmish143})));
const Hunt=lazy(()=>import("../hunt087/Hunt"));
const RidgeEntry=lazy(()=>import("../ridge067/RidgeEntry"));
const GraveyardEntry173=lazy(()=>import("../grave173/GraveyardEntry173"));
const FloorStation176=lazy(()=>import("./FloorStation176").then(m=>({default:m.FloorStation176})));
const FloorStation174=lazy(()=>import("./FloorStation174").then(m=>({default:m.FloorStation174})));
const FloorStation172=lazy(()=>import("./FloorStation172").then(m=>({default:m.FloorStation172})));
class FloorStationBoundary172 extends React.Component<{children:React.ReactNode;onClose:()=>void},{failed:boolean}>{
 state={failed:false};
 static getDerivedStateFromError(){return {failed:true};}
 render(){return this.state.failed?<div className="modal-backdrop"><div className="oak-modal" role="dialog" aria-label="Сведения о мастерской">
   <p role="status">Не удалось загрузить мастерскую. Вернись к столу и попробуй снова после обновления игры.</p>
   <button type="button" className="iron-btn" onClick={this.props.onClose}>Закрыть</button>
 </div></div>:this.props.children;}
}

type Roads={home:{title:string;text:string;choices:{id:string;label:string}[]}[];hints:string[];finished:string[];last?:string;completed:number;formats:{name:string;steps:number;camp:boolean}[];regions:Region[];knownTrails?:string[]|null};
type Resident124={id:Resident124Id;name:string;marker:boolean;relation:string;task:string;
  practice132?:{id:string;name:string;topic:string;text:string}[];
  scene:{id:string;title:string;speaker:string;text:string;status:"available"|"completed";choices:{id:string;label:string}[];response?:string}};
type Story = {
  wisdom266Trigger?:string;
  serverTime?:number; selfVitals?:SelfVitals223;
  heroMax217?:{hp:number;energy:number};
  sparks153?:SparksState153;
  travelKit182?:import("../combat061/hero179d").Hero179dKit;
  world130?:Conditions130;
  residents124?:Resident124[];
  ridgeStory?:{canOpen:boolean;mustResume:boolean};
  graveStory?:{canOpen:boolean;mustResume:boolean};
  memoryStory?:{canOpen:boolean;mustResume:boolean;location?:string};
  runeStory?:{canOpen:boolean;mustResume:boolean;location?:string};
  leshyStory?:{canOpen:boolean;mustResume:boolean;location?:string};
  shrineStory?:{canOpen:boolean;mustResume:boolean;location?:string};
  starostaStory?:{canOpen:boolean;mustResume:boolean;location?:string};
  mireStory?:{canOpen:boolean;mustResume:boolean};
  bedRest?:BedRestState;
  injuries261?:import("./BedRestModal").Injury261[];
  injuryCare261?:import("./BedRestModal").InjuryCare261[];
  injuryWait261?:number;
  injuryNotice261?:string;
  buffy245Offer?:BuffyOffer245;
  home341Offer?:BuffyOffer245;
  campaign171?:Campaign171;
  butchery172?:ButcheryState172;
  smeltery174?:SmelteryState174;
  herbalist176?:HerbalistState176;
  sanctum194?:SanctumState194;
  chronicleBook?:ChronicleProjection097; roads?:Roads; returnSummary?:ReturnSummary; mire?:Mire;
  lastUnits?:number;fever?:boolean;alarm?:boolean;tracks?:string[];recover:number;poison:number;edge?:Edge; receipt?:string; arrived?:string; intro?:string; origins?:HeroOrigin[]; revision:number; stage:number; title:string; flags:string[]; done:boolean;
  position:Point; room:string; route?:Point[]; preset?:string; name:string;
  storage648?:{enabled:boolean;admissionOpen:boolean;room:string;canEnter?:boolean;canExit?:boolean;legacyDrain?:boolean;entryPoint?:Point;exitPoint?:Point;benchPoint?:Point;commonPoint?:Point;points?:Point[];width?:number;height?:number};
  action?:string; target?:string; label?:string; trust:number;
  presets?:HeroPreset[]; intro224Seen?:boolean;intro224?:RescueIntro224;craft224?:CraftProjection224;firstEvening224?:boolean;initialRoute224?:boolean;personalStove224?:string;
  guide142?:boolean; opening142?:boolean; dialogueId142?:string; nightPhase217?:"night"|"dawn"; voicesRead217?:{id:string;title:string;choice:string;response:string}[];
  dialogue?:{speaker:string; narration?:string; text:string; choices:{id:string;label:string}[]};
  journal:{label?:string;title?:string}[]; items:Record<string,number>;
};

export function MobileShell030({onQuietBuffy245}:{onQuietBuffy245?:(active:boolean)=>void}={}) {
  const token = useGameStore(s=>s.token)!;
  const player = useGameStore(s=>s.snapshot!.me);
  const preparation261Enabled=useGameStore(s=>!!s.snapshot?.preparation261Enabled);
  const spirit153=player.sparks153?.enabled&&player.sparks153.spirit===true;
  const postBattle161=useBattleAdvice161(player.id);
  const duoBusy161=useCoop157(s=>isCoopOpen157(s.session)||s.visible);
  const sharedBusy702=useCoop156(s=>isCoopOpen156(s.session)||s.visible||s.busy);
  const fallbackPreset=player.gender==="FEMALE"?"preset_f_scout_0":"preset_m_wanderer_0";
  const [state,set] = useState<Story>();
  const sleeping251=!spirit153&&(!!state?.bedRest?.sleepUntil||!!player.sleeping251);
  const sleepOrigin251=useRef({snapshot:state?.bedRest,start:performance.now()});
  if(sleepOrigin251.current.snapshot!==state?.bedRest)sleepOrigin251.current={snapshot:state?.bedRest,start:performance.now()};
  const [saved224,setSaved224]=useState<number>();
  const floor172=state?.butchery172;
  const floor176=state?.herbalist176;
  const floor194=state?.sanctum194;
  const [floorPanel194,setFloorPanel194]=useState<SanctumPanelMode194>();
  useEffect(()=>{
    if(!floor194?.enabled||state?.edge||spirit153||floorPanel194&&state?.room!==(floorPanel194==="gate"?"herbalist_4":"sanctum_5"))setFloorPanel194(undefined);
  },[floor194?.enabled,state?.room,state?.edge,spirit153,floorPanel194]);
  const [floorPanel176,setFloorPanel176]=useState<FloorPanel176>();
  const [floorStation176,setFloorStation176]=useState<FloorStationId176>();
  const [herbalistEffect176,setHerbalistEffect176]=useState(0);
  useEffect(()=>{if(state?.room!=="herbalist_4")setHerbalistEffect176(0)},[state?.room]);
  useEffect(()=>{
    if(!floor176?.enabled||state?.edge||spirit153){setFloorPanel176(undefined);setFloorStation176(undefined);}
    else{
      if(floorPanel176&&state?.room!==({elder:"izba",gate:"smeltery_3",credit:"smeltery_3",healer:"herbalist_4",cauldron:"herbalist_4",shelf:"herbalist_4",ledger:"herbalist_4"} as const)[floorPanel176])setFloorPanel176(undefined);
      if(floorStation176&&state?.room!=="herbalist_4")setFloorStation176(undefined);
    }
  },[floor176?.enabled,state?.room,state?.edge,spirit153,floorPanel176,floorStation176]);
  const floor174=state?.smeltery174;
  const [floorPanel174,setFloorPanel174]=useState<FloorPanel174>();
  const [floorStation174,setFloorStation174]=useState<FloorStationId174>();
  const [forgeEffect174,setForgeEffect174]=useState(0);
  useEffect(()=>{if(state?.room!=="smeltery_3")setForgeEffect174(0)},[state?.room]);
  useEffect(()=>{
    if(!floor174?.enabled||state?.edge||spirit153){setFloorPanel174(undefined);setFloorStation174(undefined);}
    else{
      if(floorPanel174&&state?.room!==({elder:"izba",gate:"butchery_2",forge:"smeltery_3",anvil:"smeltery_3"} as const)[floorPanel174])setFloorPanel174(undefined);
      if(floorStation174&&state?.room!=="smeltery_3")setFloorStation174(undefined);
    }
  },[floor174?.enabled,state?.room,state?.edge,spirit153,floorPanel174,floorStation174]);
  const [floorPanel172,setFloorPanel172]=useState<FloorPanel172>();
  const [floorStation172,setFloorStation172]=useState<FloorStationId172>();
  useEffect(()=>{
    if(!floor172?.enabled||state?.edge||spirit153){
      setFloorPanel172(undefined);setFloorStation172(undefined);
    }else{
      if(floorPanel172&&state?.room!==({elder:"izba",gate:"cellar_1",ledger:"butchery_2"} as const)[floorPanel172])setFloorPanel172(undefined);
      if(floorStation172&&state?.room!=="butchery_2")setFloorStation172(undefined);
    }
  },[floor172?.enabled,state?.room,state?.edge,spirit153,floorPanel172,floorStation172]);
  const [skirmishExchange143,recordExchange143]=useState<Exchange143>();
  const [dismissedDuel143,dismissDuel143]=useState<number>();
  const firstSteps=Boolean(state?.guide142&&!state.done);
  const [hearthBeat225,setHearthBeat225]=useState<HearthKind225>();
  const openingIntro224=!!state?.presets?.length&&!!state.intro224?.pages.length&&!state.intro224Seen;
  useEffect(()=>{if(state&&!state.presets?.length)clearHeroDraft224(player.id)},[state?.presets,player.id]);
  const [guideOff,setGuideOff]=useState(()=>readGuide142(player.id));
  const [kitView,setKitView]=useState<"bag"|"gear">();
  const [firstBenchLesson220,setFirstBenchLesson220]=useState<string>();
  useEffect(()=>{if(state?.flags.includes("first_weapon_crafted")){rememberWorkbenchLesson220(player.id);setFirstBenchLesson220(undefined)}},[player.id,state?.flags]);
  const firstRoad=firstSteps&&state?.action==="depart"&&!state.edge;
  const opening=!!state?.opening142;
  const concise=firstSteps&&guideOff
    ?state?.action==="stove_inspected"?{id:"skip_stove_inspection142",target:"chest",label:"Взять лучину из сундука"}:
      state?.action==="workbench_inspected"?{id:"skip_bench_inspection142",target:"workbench",label:"Смастерить суковатую дубину"}:undefined
    :undefined;
  const goalFacts=concise&&state?{...state,action:concise.id,target:concise.target,label:concise.label}:state;
  const localGoal=objective141(goalFacts);
  const campaign=state?.campaign171;
  const goal=campaign?campaignObjective171(goalFacts):localGoal;
  // A local road or room provides actionable navigation without replacing
  // the campaign's canonical objective in the book or on the map.
  const followable=goal&&(state?.edge?localGoal:
    goal.kind==="floor172"||goal.kind==="floor174"||goal.kind==="floor176"||goal.kind==="memory175"||goal.kind==="starosta177"?goal:
    (goal.kind==="shrine178"||goal.kind==="leshy179"||goal.kind==="rune193")&&state?.room==="izba"?goal:
    state?.room==="sanctum_5"?{...goal,kind:"fixture" as const,target:"up5"}:
    state?.room==="herbalist_4"?{...goal,kind:"fixture" as const,target:"up4"}:
    state?.room==="smeltery_3"?{...goal,kind:"fixture" as const,target:"up3"}:
    state?.room==="butchery_2"?{...goal,kind:"fixture" as const,target:"up2"}:
    state?.room==="cellar_1"?localGoal:goal);
  const storyMapId=goal?.mapId??(goal&&goal.kind!=="trail"?"shelter":undefined);
  const campaignSeen=useRef<{hero:string;id:string;chapter:number;done:number}>();
  const [campaignNews,setCampaignNews]=useState<string>();
  useEffect(()=>{
    if(!campaign)return;
    const previous=campaignSeen.current, current={hero:player.id,id:campaign.chapter.id,chapter:campaign.chapter.number,done:campaign.progress.done};
    campaignSeen.current=current;
    if(!previous||previous.hero!==current.hero){
      setCampaignNews(undefined);
    }else if(previous.id!==current.id){
      setCampaignNews(current.chapter>previous.chapter?"Открыта новая глава":campaign.chapter.title);
    }else if(current.done>previous.done){
      setCampaignNews(campaign.steps.at(-1)?.title??"Новый этап завершён");
    }
  },[campaign,player.id]);
  const openCampaign=()=>{setCampaignNews(undefined);requestCampaign171(player.id);store().setActiveModal("CHRONICLE");};
  const toggleGuide=()=>{writeGuide142(player.id,!guideOff);setGuideOff(!guideOff);};
  function interactStory(){
    if(opening)void command("approach_stove142");
    else if(firstRoad&&!guideOff)openWorldMap("overgrown_edge");
    else {
      const action=concise?.id??state?.action;
      if(state?.firstEvening224&&action==="first_weapon_equipped"){setKitView("gear");return;}
      if(!state?.done&&(action==="first_weapon_crafted"||action==="skip_bench_inspection142")){setFirstBenchLesson220(action);return;}
      void command(action);
    }
  }
  const sceneRoot=useRef<HTMLElement>(null);
  const latestFollowGoal=useRef<()=>void>(()=>{});
  const conditions=useWorld130(token,state?.world130);
  const foreground=useForeground136();
  useEffect(()=>{
    if(state&&(state.chronicleBook||state.campaign171)){
      publishChronicle097({viewer:player.id,projection:state.chronicleBook??{chapters:[],objective:"free",voicesRead217:state.voicesRead217},finished:state.roads?.finished??[],
        intro224:state.intro224Seen?state.intro224:undefined,campaign171:state.campaign171,campaignAway171:!!state.edge||(!!state.shrineStory?.mustResume||!!state.leshyStory?.mustResume||!!state.runeStory?.mustResume),last:state.roads?.last,place:state.edge?.title,navigation:goal,followGoal:()=>latestFollowGoal.current()});
    }else publishChronicle097(undefined);
    return ()=>publishChronicle097(undefined);
  },[player.id,state,guideOff]);
  const [worldMapOpen,setWorldMapOpen]=useState(false);
  const [worldMapMounted,mountWorldMap]=useState(false);
  const [readOnlyJourneyMap,setReadOnlyJourneyMap]=useState(false);
  const journeyMapOrigin=useRef<HTMLElement|null>(null);
  const [worldSelection,selectWorld]=useState<string>();
  const [mapDepartureError065,setMapDepartureError065]=useState<{stop?:string;text:string}>();
  useEffect(()=>setMapDepartureError065(undefined),[worldSelection,worldMapOpen]);
  const returnFromKit=useRef(false);
  const [notesMount,setNotesMount]=useState<HTMLElement|null>(null);
  function openWorldMap(target?:string,readOnlyJourney=false){
    store().clearToast();
    if(sleeping251){showBed(true);return;}
    if(state?.edge?.buffyHut245)return;
    if(spirit153){window.dispatchEvent(new Event("sparks153-open"));return;}
    journeyMapOrigin.current=readOnlyJourney?document.querySelector<HTMLElement>('.travel094 button[aria-label="Карта текущего пути"]'):null;
    selectWorld(target);setReadOnlyJourneyMap(readOnlyJourney);
    performance.mark("shron-map:open");
    mountWorldMap(true);
    setWorldMapOpen(true);
  }
  function closeWorldMap(){
    const origin=journeyMapOrigin.current; journeyMapOrigin.current=null;
    if(origin?.isConnected)origin.focus({preventScroll:true});
    returnFromKit.current=false;
    setWorldMapOpen(false);setReadOnlyJourneyMap(false);
    selectWorld(undefined);
  }
  function prepareGear(warning:GearWarning160){
    returnFromKit.current=true;setWorldMapOpen(false);openGearPrep160(warning);
  }
  function prepareKit(){
    returnFromKit.current=true;
    setWorldMapOpen(false);
    openEquipment093();
  }
  const [huntState,saveHunt]=useState<HuntSnapshot>();
  const [huntRegion,showHunt]=useState<HuntRegion>();
  const [ridgeScreen,setRidge]=useState<"open"|"returned">();
  const [graveScreen,setGraveScreen]=useState<"open"|"returned">();
  const [memoryScreen,setMemoryScreen]=useState<"open"|"returned">();
  const [runeScreen,setRuneScreen]=useState<"open"|"returned">();
  const [leshyScreen,setLeshyScreen]=useState<"open"|"returned">();
  const [shrineScreen,setShrineScreen]=useState<"open"|"returned">();
  const [starostaScreen,setStarostaScreen]=useState<"open"|"returned">();
  const [mireTalk,showMireTalk]=useState(false);
  const [residentTalk,showResidentTalk]=useState<Resident124Id>();
  const [residentQuip,setResidentQuip]=useState<string>();
  const heardWeather=useRef(new Set<string>());
  const [travelQuip,setTravelQuip]=useState<{revision:number;line:string}>();
  function openResident(id:Resident124Id, allowQuip=true){
    store().clearToast();
    const row=state?.residents124?.find(x=>x.id===id);
    const pool=id==="eremey227"||id==="demyan227"?undefined:({elder:"borislav",savvana:"savvana",velta:"velta"} as const)[id];
    let aside:string|undefined;
    if(allowQuip&&pool&&id!=="eremey227"&&id!=="demyan227"&&row?.scene.status==="completed"&&!row.marker&&!state?.recover){
      if(conditions){
        const key=player.id+":"+id+":"+conditions.part+":"+conditions.weather;
        if(!heardWeather.current.has(key)){
          heardWeather.current.add(key);
          aside=residentWeather130(id,conditions);
        }
      }
      aside??=remark(player.id,"resident:"+row.scene.id+":"+Math.floor(Date.now()/120_000),{pool});
    }
    setResidentQuip(aside);
    showResidentTalk(id);
  }
  const residentOpener=useRef<HTMLButtonElement|null>(null);
  const [mireScreen,showMireScreen]=useState<"open"|"returned">();
  const [returned,showReturned]=useState<ReturnSummary>();
  const [bedOpen,showBed]=useState(false);
  const [bedRestResult,showBedRestResult]=useState("");
  const lastState=useRef<Story>();
  useEffect(()=>{
    const previous=lastState.current;
    lastState.current=state;
    const summary=state?.returnSummary;
    if(summary?.custody286){showReturned(undefined);return;}
    if(previous?.done && previous.edge && !state?.edge && summary && summary.revision>previous.revision)
      showReturned(summary);
    else if(!previous&&state?.done&&!state.edge&&summary&&summary.revision===state.revision){
      const seen=summary.decisionResult163?.id??(summary.battleOutcome153?.presentation714?"battle714:"+summary.revision:undefined);
      if(seen&&!markedReturn163(player.id,seen))showReturned(summary);
    }
  },[state]);
  const [error,fail] = useState("");
  const phase=useGameStore(s=>s.snapshot!.hut.phase);
  const store=useGameStore.getState;
  const [journal,read] = useState(false);
  const [busy,wait] = useState(false);
  const [descending,descend]=useState(false);
  const [walking,walk] = useState(false);
  const hero = useRef<HTMLDivElement>(null);
  const house=useGameStore(s=>s.snapshot!.hut);
  const cellarOpen702=useGameStore(s=>s.snapshot?.rooms.some(r=>r.room_code==="cellar_1"&&r.is_unlocked)??false);
  const catServerTime=useGameStore(s=>s.snapshot?.serverTime);
  const [buffyOpen245,setBuffyOpen245]=useState(false);
  const departureFeedback=useRef<{before:Story;after:Story;action:string}>();
  useEffect(()=>{
    const entry=departureFeedback.current;
    if(!entry||state?.revision!==entry.after.revision||!state.edge)return;
    departureFeedback.current=undefined;
    // The projected road controls paint before optional audio and local storage.
    let task=0;
    const frame=requestAnimationFrame(()=>{task=window.setTimeout(()=>{
      if(!isForeground136())return;
      try{
        if(entry.after.revision===entry.before.revision+1)
          cue(entry.after.edge?.sick?"combat-poison":entry.after.edge?.curse?"story-curse":"story-quest-start");
        const line=entry.before.done&&entry.after.done&&entry.after.revision===entry.before.revision+1
          ?remark(player.id,"road:"+entry.after.revision,excursionMoment({action:entry.action,old:entry.before.edge,
            next:entry.after.edge,returned:entry.after.returnSummary,revision:entry.after.revision,maxEnergy:player.max_stamina})):undefined;
        setTravelQuip(line?{revision:entry.after.revision,line}:undefined);
      }catch{/* Audio and local flavor never gate the road. */}
    },0);});
    return()=>{cancelAnimationFrame(frame);clearTimeout(task);};
  },[state?.revision,state?.edge,player.id,player.max_stamina]);
  const gate=useRef(false);
  const cardPost538=useRef<AbortController>();
  const cardFence538=useRef(false);
  const [cardRecovery538,setCardRecovery538]=useState(false);
  const [cardFeedback708,setCardFeedback708]=useState<CardFeedback708>();
  useEffect(()=>{
    if(!cardFeedback708)return;
    const timer=window.setTimeout(()=>setCardFeedback708(current=>current===cardFeedback708?undefined:current),700);
    return()=>window.clearTimeout(timer);
  },[cardFeedback708]);
  const fenceCard538=(value:boolean)=>{cardFence538.current=value;setCardRecovery538(value)};
  function recoverCard538(){
    setCardFeedback708(undefined);fenceCard538(true);fail("Сверяем бой без дополнительного хода…");
    if(gate.current){pending.current=true;cardPost538.current?.abort();return}
    void sync();
  }
  const seq=useRef(0);
  const storyClock223=useRef<ProjectionClock223>();
  const motion=useRef<Animation>();
  const channel=useRef<BroadcastChannel>();
  const pending=useRef(false);
  const sideRead=useRef<AbortController>();
  const syncRead=useRef<AbortController>();
  const returning=useRef<{revision:number;result:Promise<unknown>}>();
  const returnReadAt=useRef<number>();
  function refreshCabin(ticket:number){
    if(!isForeground136())return;
    sideRead.current?.abort();
    const controller=sideRead.current=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),2500);
    void gameApi.getSnapshot(token,controller.signal).then(snapshot=>{
      if(!controller.signal.aborted && ticket===seq.current)
        useGameStore.getState().publishSnapshot223(snapshot);
    }).catch(()=>{/* The movement was committed; keep the last authoritative hut snapshot. */}).finally(()=>{
      clearTimeout(timeout);
      if(sideRead.current===controller)sideRead.current=undefined;
    });
  }
  function rememberAutoReturn161(next:Story,previous?:Story){
    const summary=next.returnSummary;
    if(previous?.done&&previous.edge&&!next.edge&&summary&&summary.revision>previous.revision&&summary.battleOutcome153?.kind==="defeat"){
      rememberAdvice161(player.id,"road-return:"+summary.revision);
    }
  }
  const acceptsStory223=(s:Story)=>currentRequest223(requestStamp223(s),store().token)&&
    admitsClock223(storyClock223.current,projectionClock223(s,requestStamp223(s)));
  const apply=(s:Story)=>{
    if(!acceptsStory223(s))return false;
    storyClock223.current=advanceClock223(storyClock223.current,projectionClock223(s,requestStamp223(s)));
    if(s.selfVitals)store().publishVitals223(s);
    else publishSparks153(s.sparks153,s);
    set(s);
    if(s.wisdom266Trigger)signalWisdom266(s.wisdom266Trigger);
    return true;
  };
  async function sync(){
    if(!isForeground136())return;
    if(gate.current){pending.current=true;return}
    if(syncRead.current)return; // Online, broadcast and foreground may fire together.
    sideRead.current?.abort();
    const controller=syncRead.current=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),8000);
    const ticket=++seq.current;
    try {
      const latest=await request<Story>("/v030/snapshot",token,undefined,controller.signal);
      if(ticket!==seq.current||controller.signal.aborted||!apply(latest))return;
      setCardFeedback708(undefined);fenceCard538(false);
      rememberAutoReturn161(latest,lastState.current);
      fail("");
      if(latest.edge){
        store().setActiveModal("NONE");closeWorldMap();
      }
      if(!latest.edge&&(latest.done||latest.firstEvening224&&!latest.presets?.length)){
        // A resumed/new tutorial uses the same authoritative bag and actual
        // appearance as the cabin. This is one lifecycle/broadcast read, not
        // a timer or a client-side reconstruction of items.
        const snapshot=await gameApi.getSnapshot(token,controller.signal);
        if(ticket===seq.current&&!controller.signal.aborted&&store().publishSnapshot223(snapshot)&&latest.done)
          readyAdviceAtHome161(snapshot.me);
      }
    } catch {
      if(ticket===seq.current&&isForeground136())fail("Связь прервалась. Сверить прогресс?")
    } finally {
      window.clearTimeout(timeout);
      if(syncRead.current===controller)syncRead.current=undefined;
    }
  }
  useEffect(()=>{
    storyClock223.current=undefined;lastState.current=undefined;
    void sync();
    const wake=()=>{
      if(isForeground136())void sync();
      else {
        const read=syncRead.current;
        syncRead.current=undefined;
        read?.abort();
        sideRead.current?.abort();
        motion.current?.cancel();setCardFeedback708(undefined);
      }
    };
    const unsubscribe=subscribeForeground136(wake);
    const bus=typeof BroadcastChannel==="function"?new BroadcastChannel("shron-"+player.id):undefined;
    channel.current=bus;
    if(bus)bus.onmessage=()=>void sync();
    window.addEventListener("online",wake);
    window.addEventListener("shron:bed-sleep251",wake);
    const changed=()=>{bus?.postMessage("sync");wake()};
    // Optional dialogue writes have their own revision, not chapter steps.
    // Cancel a pre-receipt read and reconcile the chronicle once after commit.
    const voiceChanged=()=>{syncRead.current?.abort();syncRead.current=undefined;changed();};
    window.addEventListener("shron:voices230-changed",voiceChanged);
    window.addEventListener("workshop-sync",changed);
    window.addEventListener("shron:duo157-finish",changed);
    window.addEventListener("shron:floor172:unlock",wake);
    window.addEventListener("shron:floor174:changed",wake);
    window.addEventListener("shron:floor176:changed",wake);
    window.addEventListener("shron:floor194:changed",wake);
    return ()=>{
      seq.current++;syncRead.current?.abort();syncRead.current=undefined;sideRead.current?.abort();motion.current?.cancel();bus?.close();
      window.removeEventListener("shron:voices230-changed",voiceChanged);
      window.removeEventListener("workshop-sync",changed);
      window.removeEventListener("shron:duo157-finish",changed);
      window.removeEventListener("shron:floor172:unlock",wake);
      window.removeEventListener("shron:floor174:changed",wake);
      window.removeEventListener("shron:floor176:changed",wake);
      window.removeEventListener("shron:floor194:changed",wake);
      window.removeEventListener("online",wake);
      window.removeEventListener("shron:bed-sleep251",wake);
      unsubscribe();
    }
  },[token,player.id]);
  useEffect(()=>{
    if(!foreground||!state?.recover||state.edge)return;
    const timeout=window.setTimeout(()=>void sync(),(state.recover+1)*1000);
    return ()=>window.clearTimeout(timeout);
  },[foreground,state?.recover,state?.revision,state?.edge]);
  async function command(action?:string,goal?:Point,draft?:HeroDraft,floorQuote?:string,floorDebitConfirm?:string){
    if(!state || !action || gate.current || (cardFence538.current&&state.edge?.card431))return;
    if(sleeping251 && action!=="bed_collect"){if(action==="bed"||action==="bed_open")showBed(true);return;}
    store().clearToast();
    if(worldMapOpen&&isDeparture137(action))setMapDepartureError065(undefined);
    if(state.done&&!state.edge&&(action==="down"||action==="bench"||action==="storage648:bench"))void store().loadCraftingBook();
    gate.current=true;
    syncRead.current?.abort();syncRead.current=undefined;
    sideRead.current?.abort();
    const ticket=++seq.current;
    wait(true);fail("");
    const controller=new AbortController();
    const cardAction538=!!state.edge?.card431&&action.startsWith("card431:");
    if(cardAction538){cardPost538.current=controller;setCardFeedback708(undefined);}
    const timeout=window.setTimeout(()=>controller.abort(),12000);
    try{
      const entering=state.done&&!state.edge&&isDeparture137(action);
      if(entering)markTravel137("command");
      const post=request<Story>("/v030/command",token,{revision:state.revision,action,goal,...draft,...(floorQuote?{floorQuote}:{}),...(floorDebitConfirm?{floorDebitConfirm}:{})},controller.signal,
        entering?()=>markTravel137("headers"):undefined);
      const next=entering?await confirmedDeparture137(post,
        signal=>request<Story>("/v030/snapshot",token,undefined,signal),state.revision,isForeground136):await post;
      if(ticket!==seq.current)return;
      if(next.revision<state.revision||!acceptsStory223(next)){if(cardAction538)fenceCard538(true);pending.current=true;return;}
      if(entering&&confirmsDeparture137(next,state.revision)){
        if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
        markTravel137("authority");
        // A departure has no hut walk to complete. Publish the authoritative
        // controls before the map's GPU teardown, audio or decorative art.
        departureFeedback.current={before:state,after:next,action};
        walk(false);apply(next);closeWorldMap();
        channel.current?.postMessage(next.revision);
        return;
      }
      if(next.returnSummary?.custody286 && next.returnSummary.revision===next.revision && !next.edge && next.revision===state.revision+1){
        // The committed capture is not a return to the hut. Open the existing
        // prison/tale surface immediately while re-reading the authoritative profile.
        walk(false);apply(next);showReturned(undefined);closeWorldMap();
        useGameStore.setState(({snapshot})=>snapshot?{snapshot:{...snapshot,me:{...snapshot.me,
          fate201_tale_active:true,fate201_tale_saved:true,fate201_custody286:true}}}:{});
        store().setActiveModal("TALE201");channel.current?.postMessage(next.revision);
        if(isForeground136()){
          try{const snapshot=await gameApi.getSnapshot(token,controller.signal);
            if(ticket===seq.current&&!controller.signal.aborted)store().publishSnapshot223(snapshot);
          }catch{pending.current=true;}
        }else pending.current=true;
        return;
      }
      if(next.revision===state.revision+1){
        if(next.firstEvening224)setSaved224(next.revision);
        if(action==="strike"&&state.edge&&next.edge&&fighting143(state.done,state.stage,state.edge))
          recordExchange143(exchange143(state.edge,next.edge,next.revision));
        else if(action==="retreat"&&state.edge&&next.edge?.shishigaOutcome143==="retreat"&&fighting143(state.done,state.stage,state.edge))
          recordExchange143({revision:next.revision,events:[],kind:"retreat"});
        else if(skirmishExchange143)recordExchange143(undefined);
        if((next.roads?.finished?.length||0)>(state.roads?.finished?.length||0)&&!state.edge)cue("chapter-complete");
        else if(action.startsWith("tale:")||action.startsWith("resident124:"))cue("story-consequence");
        else if(next.edge?.gear?.some((i,n)=>!i.now && state.edge?.gear?.[n]?.now))cue("item-break");
        else if(next.edge?.sick && !state.edge?.sick)cue("combat-poison");
        else if(next.edge?.curse && !state.edge?.curse)cue("story-curse");
        else if(next.edge?.complete && !state.edge?.complete)cue("story-quest-complete");
        else if(next.done && !state.done)cue("chapter-complete");
        else if(next.arrived==="door")cue("door-open");
        else if(next.arrived==="chest")cue("chest-open");
        else if(next.arrived==="bed")cue("combat-heal");
        else if(action==="strike")cue(next.edge?.enemy?"combat-sword-hit":"combat-monster-death");
        else if(action.startsWith("use:")){
          const used=state.edge?.supplies?.find(i=>"use:"+i.id===action);
          cue(/рыба|Паёк/.test(used?.name||"")?"item-eat":used?.name==="Повязка"?"combat-heal":"item-drink");
        }
        else if(action==="mend")cue("item-repair");
        else if(!state.edge && next.edge)cue("story-quest-start");
        else if(state.edge && !next.edge)cue(next.recover?"combat-player-hurt":next.lastUnits?"loot-common":"transition-yav");
        else if(next.edge?.enemy)cue("story-danger");
        else if(state.dialogue || state.edge?.event)cue("dialogue-choice");
        else if(next.stage===8 && state.stage!==8)cue("story-siege-horn");
      }
      channel.current?.postMessage(next.revision);
      const path=next.route;
      if(path && path.length>1){
        const length=path.reduce((n,[x,y],i)=>i?n+Math.hypot(x-path[i-1][0],y-path[i-1][1]):0,0);
        const duration=roomWalkDuration227(length,player.appearance?.preset);
        if(length>1 && isForeground136()){
          const reduce=matchMedia("(prefers-reduced-motion: reduce)").matches;
          if(hero.current&&!reduce){
            descend(action==="storage648:enter" || action==="storage648:exit" || action==="down" || action==="down2" || action==="down3" || action==="down4" || action==="down5" || action==="descended_to_cellar_1");walk(true);
            try{motion.current=followRoute(hero.current,path,duration)}catch{/* Static pose still applies the server result. */}
          }
          // The server also gates the next move until arrival. Keep that wait
          // under reduced motion, but never let a stalled animation lock input.
          let timer=0;
          const arrival=new Promise<void>(resolve=>{timer=window.setTimeout(resolve,duration+(motion.current?180:0));});
          try{
            if(motion.current)await Promise.race([motion.current.finished.then(()=>{},()=>{}),arrival]);
            else if(next.done)await arrival;
          }finally{window.clearTimeout(timer);}
        }
      }
      if(ticket!==seq.current)return;
      if(!acceptsStory223(next)){pending.current=true;return;}
      const line=state.done&&next.done&&!state.edge?.buffyHut245&&!next.edge?.buffyHut245&&next.revision===state.revision+1
        ?remark(player.id,"road:"+next.revision,excursionMoment({action,old:state.edge,next:next.edge,
          returned:next.returnSummary,revision:next.revision,maxEnergy:player.max_stamina})):undefined;
      rememberAutoReturn161(next,state);
      flushSync(()=>{
        setTravelQuip(line?{revision:next.revision,line}:undefined);
        walk(false);
        const applied=apply(next);
        if(applied&&cardAction538&&!controller.signal.aborted&&!cardFence538.current&&isForeground136())
          setCardFeedback708(acceptedCardFeedback708(state,next,action));
        else setCardFeedback708(undefined);
        if(next.edge || next.room!=="izba")closeWorldMap();
        if(PRIVATE_PROLOGUE225&&state.firstEvening224&&!state.done&&next.revision===state.revision+1){
          const burning=next.personalStove224?.toLowerCase()==="burning";
          if(action==="stove_inspected")setHearthBeat225(burning?"burning":"embers");
          if(action==="stove_lit"&&burning)setHearthBeat225(state.personalStove224?.toLowerCase()==="burning"?"burning":"lit");
        }
      });
      motion.current?.cancel();motion.current=undefined;
      if(state.edge && !state.edge.buffyHut245 && !next.edge && next.receipt && !(next.returnSummary && next.returnSummary.revision>state.revision)){
        if(!state.done){
          // Tutorial key is a distinct quest fact, not a row in edge.bag.
          // Render the server's committed home receipt, including legal key
          // transfer, instead of incorrectly inferring a result from stacks.
          store().showToast(next.receipt);
        }else{
          const amount=state.edge.area && next.lastUnits!=null?next.lastUnits:Object.values(state.edge.bag).reduce((sum,item)=>sum+item.qty,0);
          store().showToast(next.recover?"Ранение · потеряна часть сырья. Отдых 2 мин.":amount?"В сумке · "+amount+" ед. находок":"Возвращение в избу");
        }
      }
      if(action==="floor176:restore"&&next.revision===state.revision+1&&next.herbalist176?.fired){setHerbalistEffect176(v=>v+1);cue("item-repair");}
      if(action==="floor176:treat"&&next.revision===state.revision+1)cue("combat-heal");
      if(action==="floor174:restore"&&next.revision===state.revision+1&&next.smeltery174?.fired){setForgeEffect174(v=>v+1);cue("item-repair");}
      if(action.startsWith("resident124:"))return; // Dialogue has no inventory or hut writes.
      if(next.done && !next.edge){
        if(next.arrived===action && cabinNavigation.has(action)){
          if(action==="door" && !pending.current)openWorldMap();
          else if(!pending.current||action.startsWith("floor172:")||action.startsWith("floor174:")||action.startsWith("floor176:")||action.startsWith("floor194:")){
            if(action==="floor194:inspect")setFloorPanel194("gate");
            else if(action==="floor194:altar")setFloorPanel194("altar");
            else if(action==="floor176:inspect")setFloorPanel176("gate");
            else if(action.startsWith("floor176:station:"))setFloorPanel176(action.substring("floor176:station:".length) as FloorPanel176);
            else if(action==="floor174:inspect")setFloorPanel174("gate");
            else if(action==="floor174:station:forge174"){
              if(next.herbalist176?.enabled&&next.herbalist176.eligible&&next.herbalist176.marked&&!next.herbalist176.open&&next.herbalist176.cost?.some(x=>x.code==="eternal_ember"&&x.missing>0))setFloorPanel176("credit");
              else setFloorPanel174("forge");
            }
            else if(action==="floor174:station:anvil174")setFloorPanel174("anvil");
            else if(action==="floor174:station:grind174")setFloorStation174("grind174");
            else if(action==="floor172:mark")setFloorPanel172("gate");
            else if(action==="floor172:inspect")setFloorPanel172("ledger");
            else if(action.startsWith("floor172:station:"))setFloorStation172(action.substring("floor172:station:".length) as FloorStationId172);
            if(action==="bed_open"){showBedRestResult("");showBed(true)}
            const modal=({"storage648:bench":"WORKBENCH","storage648:chest":"CHEST",bench:"WORKBENCH",chest:"CHEST",stove:"STOVE","floor172:chest":"CHEST","floor174:chest":"CHEST","floor176:chest":"CHEST"} as const)[action as "bench"];
            if(modal)store().setActiveModal(modal);
          }
          // The confirmed navigation response already contains the new position.
          // Chest/stove still refresh shared stocks; rest/loot keep the full read below.
          const [x,y]=next.position;
          const position={room_location:next.room,pos_x:x/540,pos_y:y/960};
          useGameStore.setState(({snapshot})=>snapshot?{snapshot:{
            ...snapshot,me:{...snapshot.me,...position},
            residents:snapshot.residents.map(r=>r.id===snapshot.me.id?{...r,...position,motion_rev:next.revision}:r),
          }}:{});
          // Permission/quote depends on the authoritative arrival deadline.
          // Re-read once after the physical approach rather than guess it or
          // poll; only then can the confirmed unlock control become active.
          if(action==="floor172:mark"||action==="floor174:inspect"||action.startsWith("floor174:station:")||action==="floor176:inspect"||action.startsWith("floor176:station:")||action==="floor194:inspect")pending.current=true;
          else if((!next.selfVitals||action==="bed_open"||action==="storage648:chest"||action==="chest"||action==="floor172:chest"||action==="floor174:chest"||action==="floor176:chest"||action==="stove") && !pending.current)refreshCabin(ticket);
          return;
        }
        const flight=gameApi.getSnapshot(token,controller.signal);
        if(state.edge) returning.current={revision:next.revision,result:flight};
        const snapshot=await flight;
        if(ticket!==seq.current)return;
        if(store().publishSnapshot223(snapshot))readyAdviceAtHome161(snapshot.me);
        if(state.edge) returnReadAt.current=next.revision;
        if(next.arrived==="bed"){
          const me=snapshot.me;
          store().showToast("Отдых · здоровье "+me.hp+"/"+me.max_hp+" · силы "+me.stamina+"/"+me.max_stamina);
        }
        if((action==="rest" || action==="bed_nap" || action==="bed_collect") && bedOpen){
          const hp=snapshot.me.hp-player.hp, stamina=snapshot.me.stamina-player.stamina;
          if(hp>0 || stamina>0)cue("combat-heal");
          showBedRestResult(hp>0 || stamina>0
            ?[hp>0 && "Здоровье +"+hp, stamina>0 && "Силы +"+stamina].filter(Boolean).join(" · ")
            :snapshot.me.hp>=snapshot.me.max_hp && snapshot.me.stamina>=snapshot.me.max_stamina
              ?"Здоровье и силы уже полные.":"Нужно ещё немного времени.");
        }
      }else if(next.firstEvening224&&!next.edge&&next.revision>state.revision&&(
        // Creation changes preset/gender/skills; return and tutorial supplies
        // change actual inventory; craft/equip must hydrate the shared rig.
        // Only confirmed material changes or these specific transitions
        // warrant a full read. Dialogue and ordinary movement stay cheap.
        !!state.presets?.length&&!next.presets?.length||!!state.edge||
        ["first_weapon_crafted","skip_bench_inspection142","first_weapon_equipped",
          "tinder_collected","firewood_collected","stove_lit","cellar_key_found",
          "hatch_unlocked","loot_deposited_to_chest"].includes(action))){
        if(isForeground136()){
          const snapshot=await gameApi.getSnapshot(token,controller.signal);
          if(ticket===seq.current&&!controller.signal.aborted)store().publishSnapshot223(snapshot);
        }else pending.current=true;
      }
    }catch(e){
      if(ticket===seq.current){
        if(cardAction538){fenceCard538(true);fail("Команда не подтверждена. Сверяем состояние без нового хода.");pending.current=true}
        else if(worldMapOpen&&isDeparture137(action)){
          // A rejected duration must explain itself on the map itself, not
          // in a toast underneath its portal. Do not guess route capacity.
          setMapDepartureError065({stop:worldSelection,text:e instanceof TypeError||controller.signal.aborted
            ?"Связь прервалась. Уточняем состояние похода.":(e as Error).message});
          pending.current=true;
        }else if(e instanceof TypeError || controller.signal.aborted)pending.current=true;
        else {store().showToast((e as Error).message);pending.current=true}
      }
    }finally{
      clearTimeout(timeout);
      controller.abort();
      if(cardPost538.current===controller)cardPost538.current=undefined;
      returning.current=undefined;
      gate.current=false;wait(false);walk(false);
      if(pending.current){pending.current=false;void sync()}
    }
  }
  useEffect(()=>{
    if(!foreground || !worldMapOpen || !state?.recover)return;
    const id=window.setTimeout(()=>void sync(),state.recover*1000+100);
    return ()=>clearTimeout(id);
  },[foreground,worldMapOpen,state?.recover]);
  useEffect(()=>{
    if(!foreground || !state?.done || state.edge || !house.hearth?.refresh)return;
    const timer=window.setTimeout(()=>{if(isForeground136())void sync()},house.hearth.refresh*1000+100);
    return ()=>clearTimeout(timer);
  },[foreground,house.hearth,state?.done,state?.edge]);
  const cellarWorkbench=Boolean(state?.done && !state.edge && (state.room==="cellar_1"||state.room==="storage_648"));
  useEffect(()=>{if(cellarWorkbench)void store().loadCraftingBook()},[cellarWorkbench,token,store]);
  const panel=useGameStore(s=>s.activeModal);
  useEffect(()=>{
    if(!sleeping251)return;
    motion.current?.cancel();motion.current=undefined;walk(false);
    closeWorldMap();showMireTalk(false);showResidentTalk(undefined);setBuffyOpen245(false);
    showMireScreen(undefined);showHunt(undefined);setRidge(undefined);setGraveScreen(undefined);setMemoryScreen(undefined);
    setStarostaScreen(undefined);setShrineScreen(undefined);setLeshyScreen(undefined);setRuneScreen(undefined);
    setFloorPanel172(undefined);setFloorStation172(undefined);setFloorPanel174(undefined);setFloorStation174(undefined);
    setFloorPanel176(undefined);setFloorStation176(undefined);setFloorPanel194(undefined);
    if(!["NONE","BAG","CHARACTER201","CHRONICLE","COMMUNITY_CHRONICLE"].includes(store().activeModal))store().setActiveModal("NONE");
  },[sleeping251]);
  useEffect(()=>{
    if(panel!=="NONE" || !returnFromKit.current)return;
    returnFromKit.current=false;
    if(state?.done && state.room==="izba" && !state.edge) {
      // Retain the selected point; returning from the bag never enters a route.
      setWorldMapOpen(true);
    }
  },[panel,state?.done,state?.room,state?.edge]);
  useEffect(()=>{
    if(panel!=="CHRONICLE"){setNotesMount(null);return;}
    const refresh=()=>{
      const next=document.querySelector<HTMLElement>("[data-travel-notes-093]");
      setNotesMount(old=>old===next?old:next);
    };
    refresh();
    const observer=new MutationObserver(refresh);
    observer.observe(document.body,{childList:true,subtree:true});
    return ()=>observer.disconnect();
  },[panel]);
  useEffect(listen,[]);
  const prior=useRef(panel);
  useEffect(()=>{
    if(panel!==prior.current){
      if(panel==="BAG")cue("ui-inventory");
      if(panel==="CHRONICLE"||panel==="COMMUNITY_CHRONICLE")cue("book-open");
      if(panel==="NONE")cue("ui-close");
      prior.current=panel;
    }
  },[panel]);
  useEffect(()=>{
    if(openingIntro224)return; // The prologue controls only the existing mixer while it is mounted.
    const trip=state?.edge, night=conditions?conditions.part==="night":phase==="NIGHT";
    const danger=trip?.scene==="ancient_sanctum" || trip?.title==="Разлом под корнями";
    if(panel==="CHRONICLE"||panel==="COMMUNITY_CHRONICLE")scene("12-chronicle","tavern");
    else if(panel==="WORKBENCH"||floorStation174)scene("01-yav","forge");
    else if(trip?.enemy)scene("06-combat",roadAmbient227(trip.regionId,trip.title,conditions));
    else if(state?.stage===8&&!state.done&&state.nightPhase217!=="dawn")scene("06-combat","night");
    else if(trip?.buffyHut245)scene("12-chronicle",homeAmbient227("izba",house.hearth?.state,night,conditions?.weather,false,false));
    else if(trip)scene(danger?"05-nav":trip.event?"12-chronicle":"01-yav",roadAmbient227(trip.regionId,trip.title,conditions));
    else if(panel==="COMMUNITY"&&phase==="NIGHT")scene("06-combat","night");
    else if(!state?.done)scene("09-prologue",state?.personalStove224?.toLowerCase()==="burning"||state?.flags.includes("stove_lit")?"campfire":"rain");
    else scene(night?"05-nav":"01-yav",homeAmbient227(state.room,house.hearth?.state,night,conditions?.weather,!!floor174?.restored,!!floor176?.restored));
  },[state,panel,house.hearth?.state,phase,floorStation174,floor174?.restored,floor176?.restored,openingIntro224,conditions?.part,conditions?.weather]);
  const forceRune193=!!state?.runeStory?.mustResume&&runeScreen!=="returned";
  const openRune193=forceRune193||runeScreen==="open";
  useEffect(()=>{
    if(runeScreen==="returned"&&!state?.runeStory?.mustResume)setRuneScreen(undefined);
  },[runeScreen,state?.runeStory?.mustResume]);
  function leaveRune193(){setRuneScreen("returned");void sync();channel.current?.postMessage("sync");}
  function enterRune193(){
    // The server exposes a personal eligibility route independent of either
    // old expedition. Nothing here changes the old map lock or community tier.
    if(!busy&&!walking&&!spirit153&&!state?.edge&&state?.room==="izba"&&state.runeStory?.canOpen){
      if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
      store().setActiveModal("NONE");showMireTalk(false);showResidentTalk(undefined);closeWorldMap();
      setFloorPanel172(undefined);setFloorStation172(undefined);setFloorPanel174(undefined);setFloorStation174(undefined);
      setFloorPanel176(undefined);setFloorStation176(undefined);
      setRuneScreen("open");
    }
  }
  useEffect(()=>{
    if(openRune193){store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);}
  },[openRune193]);
  const forceLeshy179=!!state?.leshyStory?.mustResume&&leshyScreen!=="returned";
  const openLeshy179=forceLeshy179||leshyScreen==="open";
  useEffect(()=>{
    if(leshyScreen==="returned"&&!state?.leshyStory?.mustResume)setLeshyScreen(undefined);
  },[leshyScreen,state?.leshyStory?.mustResume]);
  function leaveLeshy179(){setLeshyScreen("returned");void sync();channel.current?.postMessage("sync");}
  function enterLeshy179(){
    // The server exposes a personal eligibility route independent of either
    // old expedition. Nothing here changes the old map lock or community tier.
    if(!busy&&!walking&&!spirit153&&!state?.edge&&state?.room==="izba"&&state.leshyStory?.canOpen){
      if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
      store().setActiveModal("NONE");showMireTalk(false);showResidentTalk(undefined);closeWorldMap();
      setFloorPanel172(undefined);setFloorStation172(undefined);setFloorPanel174(undefined);setFloorStation174(undefined);
      setFloorPanel176(undefined);setFloorStation176(undefined);
      setLeshyScreen("open");
    }
  }
  useEffect(()=>{
    if(openLeshy179){store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);}
  },[openLeshy179]);
  const forceShrine178=!!state?.shrineStory?.mustResume&&shrineScreen!=="returned";
  const openShrine178=forceShrine178||shrineScreen==="open";
  useEffect(()=>{
    if(shrineScreen==="returned"&&!state?.shrineStory?.mustResume)setShrineScreen(undefined);
  },[shrineScreen,state?.shrineStory?.mustResume]);
  function leaveShrine178(){setShrineScreen("returned");void sync();channel.current?.postMessage("sync");}
  function enterShrine178(){
    // The server exposes a personal eligibility route independent of either
    // old expedition. Nothing here changes the old map lock or community tier.
    if(!busy&&!walking&&!spirit153&&!state?.edge&&state?.room==="izba"&&state.shrineStory?.canOpen){
      if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
      store().setActiveModal("NONE");showMireTalk(false);showResidentTalk(undefined);closeWorldMap();
      setFloorPanel172(undefined);setFloorStation172(undefined);setFloorPanel174(undefined);setFloorStation174(undefined);
      setFloorPanel176(undefined);setFloorStation176(undefined);
      setShrineScreen("open");
    }
  }
  useEffect(()=>{
    if(openShrine178){store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);}
  },[openShrine178]);
  const forceStarosta177=!!state?.starostaStory?.mustResume&&starostaScreen!=="returned";
  const openStarosta177=forceStarosta177||starostaScreen==="open";
  useEffect(()=>{
    if(starostaScreen==="returned"&&!state?.starostaStory?.mustResume)setStarostaScreen(undefined);
  },[starostaScreen,state?.starostaStory?.mustResume]);
  function leaveStarosta177(){setStarostaScreen("returned");void sync();channel.current?.postMessage("sync");}
  function enterStarosta177(){
    if(!busy&&!walking&&!spirit153&&state?.starostaStory?.canOpen){
      if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
      store().setActiveModal("NONE");showMireTalk(false);showResidentTalk(undefined);closeWorldMap();
      setFloorPanel172(undefined);setFloorStation172(undefined);setFloorPanel174(undefined);setFloorStation174(undefined);
      setFloorPanel176(undefined);setFloorStation176(undefined);
      setStarostaScreen("open");
    }
  }
  useEffect(()=>{
    if(openStarosta177){store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);}
  },[openStarosta177]);
  const forceMemory175=!!state?.memoryStory?.mustResume&&memoryScreen!=="returned";
  const openMemory175=forceMemory175||memoryScreen==="open";
  useEffect(()=>{
    if(memoryScreen==="returned"&&!state?.memoryStory?.mustResume)setMemoryScreen(undefined);
  },[memoryScreen,state?.memoryStory?.mustResume]);
  function leaveMemory175(){setMemoryScreen("returned");void sync();channel.current?.postMessage("sync");}
  function enterMemory175(){
    if(!busy&&!walking&&!spirit153&&state?.memoryStory?.canOpen){
      if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
      store().setActiveModal("NONE");showMireTalk(false);showResidentTalk(undefined);closeWorldMap();
      setFloorPanel172(undefined);setFloorStation172(undefined);setFloorPanel174(undefined);setFloorStation174(undefined);
      setMemoryScreen("open");
    }
  }
  useEffect(()=>{
    if(openMemory175){store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);}
  },[openMemory175]);
  const forceGrave173=!!state?.graveStory?.mustResume&&graveScreen!=="returned";
  const openGrave173=forceGrave173||graveScreen==="open";
  useEffect(()=>{
    if(graveScreen==="returned"&&!state?.graveStory?.mustResume)setGraveScreen(undefined);
  },[graveScreen,state?.graveStory?.mustResume]);
  function leaveGrave173(){setGraveScreen("returned");void sync();channel.current?.postMessage("sync");}
  function enterGrave173(){
    if(!busy&&!walking&&!spirit153&&state?.room==="izba"&&state?.graveStory?.canOpen){
      if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
      store().setActiveModal("NONE");showMireTalk(false);showResidentTalk(undefined);closeWorldMap();
      setGraveScreen("open");
    }
  }
  useEffect(()=>{
    if(openGrave173){store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);}
  },[openGrave173]);
  const forceRidge=!!state?.ridgeStory?.mustResume&&ridgeScreen!=="returned";
  const openRidge=forceRidge||ridgeScreen==="open";
  useEffect(()=>{
    if(ridgeScreen==="returned"&&!state?.ridgeStory?.mustResume)setRidge(undefined);
  },[ridgeScreen,state?.ridgeStory?.mustResume]);
  function leaveRidge(){
    setRidge("returned");void sync();channel.current?.postMessage("sync");
  }
  function enterRidge(){if(!busy&&state?.ridgeStory?.canOpen){if(postBattle161?.homeReady)dismissAdvice161(postBattle161);store().setActiveModal("NONE");showMireTalk(false);setRidge("open");}}
  const forceMire=!!state?.mireStory?.mustResume&&mireScreen!=="returned";
  const openMire=forceMire||mireScreen==="open";
  const canWarmMire=!!state?.mireStory?.canOpen&&!state.edge&&!openMire&&!openShrine178&&!openLeshy179;
  useEffect(()=>foreground&&canWarmMire?warmMireStory():undefined,[foreground,canWarmMire]);
  const huntCanRead=!!state?.done&&!state.edge&&!openRidge&&!openMire&&!openGrave173&&!openMemory175&&!openStarosta177&&!openShrine178&&!openLeshy179;
  useEffect(()=>{
    if(!foreground||!huntCanRead||huntRegion)return;
    const controller=new AbortController();
    let reading=false;
    const update=()=>{if(!reading&&isForeground136()){reading=true;void readHunt(token,controller.signal).then(result=>{
      if(!controller.signal.aborted)saveHunt(old=>!old||result.revision>=old.revision?result:old);
    }).catch(()=>{}).finally(()=>{reading=false;});}};
    update();
    window.addEventListener("online",update);
    return()=>{controller.abort();window.removeEventListener("online",update);};
  },[foreground,token,huntCanRead,huntRegion]);
  const activeHunt= huntCanRead ? huntRegion??(huntState?.status!=="idle"?huntState?.region:undefined) : undefined;
  const recoveringHome223=!!state?.done&&!state.edge&&!openRidge&&!openMire&&!openGrave173&&!openMemory175&&!openStarosta177&&!openShrine178&&!openLeshy179&&!openRune193&&!activeHunt&&!duoBusy161&&!spirit153&&!player.fate201_tale_active&&
    (player.hp<player.max_hp||player.stamina<player.max_stamina);
  useEffect(()=>{
    if(!foreground||!recoveringHome223)return;
    // Interval is intentionally coarse and never mutates or retries a command.
    // The existing foreground/online sync covers immediate wake and recovery.
    const timer=window.setInterval(()=>{
      if(isForeground136()&&navigator.onLine&&!gate.current&&!syncRead.current&&!sideRead.current)
        void store().refreshSnapshot223();
    },RECOVERY_REFRESH223);
    return()=>window.clearInterval(timer);
  },[foreground,recoveringHome223,token,player.id]);
  const adviceAtHome161=!!state?.done&&!state.edge&&!openRidge&&!openMire&&!openGrave173&&!openMemory175&&!openStarosta177&&!openShrine178&&!openLeshy179&&!activeHunt&&!duoBusy161&&!spirit153;
  // Normally the existing return sync marks this ready. If its result was superseded,
  // perform one read-only sync once the actual shelter view is active; never open a modal outside it.
  useEffect(()=>{
    if(!postBattle161||postBattle161.homeReady||!adviceAtHome161||!foreground||busy)return;
    const controller=new AbortController();
    let timeout:number|undefined;
    // Give the existing return sync first opportunity; normally it completes before this one-shot fallback.
    const delay=window.setTimeout(()=>{
      if(syncRead.current||controller.signal.aborted)return;
      timeout=window.setTimeout(()=>controller.abort(),5000);
      void gameApi.getSnapshot(token,controller.signal).then(snapshot=>{
        if(!controller.signal.aborted&&snapshot.me.id===player.id&&store().publishSnapshot223(snapshot))readyAdviceAtHome161(snapshot.me);
      }).catch(()=>{/* Remain silent until a normal return/reconnect refresh. */}).finally(()=>clearTimeout(timeout));
    },500);
    return()=>{clearTimeout(delay);clearTimeout(timeout);controller.abort();};
  },[postBattle161?.key,postBattle161?.homeReady,adviceAtHome161,foreground,busy,token,player.id]);
  const homeTip161=postBattle161?.homeReady&&adviceAtHome161&&player.in_home===true&&!player.on_road?homeAdvice161(player.inventory):undefined;
  const showHomeTip161=homeTip161&&postBattle161;
  function closeReturn163(){store().clearToast();markReturn163(player.id,returned?.decisionResult163?.id??(returned?.battleOutcome153?.presentation714?"battle714:"+returned.revision:undefined));showReturned(undefined);}
  function followHomeTip161(){
    if(!postBattle161||!homeTip161||!adviceAtHome161||busy||walking||player.status!=="IDLE")return;
    const live=store().snapshot?.me;
    if(live?.id!==player.id||live.status!=="IDLE"||live.in_home!==true||live.on_road||live.sparks153?.spirit)return;
    dismissAdvice161(postBattle161);closeReturn163();openCurrentHomeAdvice161();
  }
  const postBattlePanel161=showHomeTip161&&<HomeAdvice161 pending={postBattle161!} advice={homeTip161!}
    disabled={busy||walking||player.status!=="IDLE"} onOpen={followHomeTip161}/>;
  // The tracking overlay is a read-only view over the signed inventory and
  // admitted destinations already loaded for travel/hunts. No new polling.
  const gathering160=useTrackingProgress160();
  useEffect(()=>{
    const atHome=!!state?.done&&!state.edge&&!openRidge&&!openMire&&!openGrave173&&!openMemory175&&!openStarosta177&&!openShrine178&&!openLeshy179&&!activeHunt&&!spirit153;
    publishAdmission160({owner:player.id,
      roads:atHome?(state?.roads?.regions??[]).filter(r=>regularMapDiscovered220(r.lock,false)).flatMap(r=>r.id??world093Routes[r.name]?.id??[]):[],
      trails:atHome?areas.filter(([id],index)=>(!state?.roads?.knownTrails||state.roads.knownTrails.includes(id)||(id==="rotting_marsh"&&house.short_mire_174)||(id==="burnt_graveyard"&&house.short_graveyard_176))&&trailMapDiscovered220(index,house.season_chapter,id,!!house.short_mire_174,!!house.short_graveyard_176)).map(([id])=>id):[],
      foes:atHome?(huntState?.enemies??[]).filter(f=>huntState?.regions[f.region]):[],
      completed:atHome?(state?.roads?.completed??0):0});
  },[player.id,state?.done,state?.edge,state?.roads,openRidge,openMire,openGrave173,openMemory175,openStarosta177,openShrine178,openLeshy179,activeHunt,spirit153,house.season_chapter,house.short_mire_174,house.short_graveyard_176,huntState]);
  function followGather160(){
    if(!state?.done||state.edge||spirit153||busy||walking)return;
    const find="button[data-goal-fixture141]";
    const ready=gathering160.progress.complete||!gathering160.stops.length;
    const trackedId=gathering160.tracked?.recipeId;
    if(state.room==="sanctum_5"){showGoalTarget(find,"up5");return;}
    if(state.room==="herbalist_4"){
      const dest=/^(supply:(washed_rag_wrap|sinew_wrap|wolf_field_kit|guard_press)|native:field_wrap:)/.test(trackedId??"")?"healer":
        /^(supply:(charcoal_filter|bone_filter|leech_filter|wreath_poultice|marsh_light_infusion|cold_filter)|native:(antivenom|tonic):)/.test(trackedId??"")?"cauldron":
        /^native:amber_ward_talisman:/.test(trackedId??"")?"shelf":"up4";
      showGoalTarget(find,ready?dest:"up4");return;
    }
    if(state.room==="smeltery_3"){
      const dest=trackedId?.startsWith("supply:floor174_")?"forge174":
        /^native:(smith_hammer|spiked_club|iron_pick_axe|polearm_pike|iron_cleaver):/.test(trackedId??"")?"anvil174":"up3";
      showGoalTarget(find,ready?dest:"up3");return;
    }
    if(state.room==="butchery_2"){
      if(ready&&trackedId?.startsWith("supply:floor174_")){showGoalTarget(find,"lower_hatch174");return;}
      const floorStation=trackedId==="supply:floor172_tan_pelt"||trackedId==="supply:washed_rag_wrap"?"vat172":
        ["supply:hearth_game","supply:fish_on_chips","supply:raven_drying"].includes(trackedId??"")?"drying172":
        ["supply:sinew_wrap","supply:wolf_field_kit","supply:hunter_smoke"].includes(trackedId??"")?"table172":undefined;
      showGoalTarget(find,ready&&floorStation?floorStation:"up2");return;
    }
    if(ready&&(trackedId==="supply:floor172_tan_pelt"||trackedId?.startsWith("supply:floor174_"))&&state.room==="cellar_1"){
      showGoalTarget(find,"rune_door172");return;
    }
    if(ready){
      if(gathering160.tracked?.recipeId.startsWith("needs170:")){
        openNeeds170();return;
      }
      if(gathering160.tracked?.recipeId.startsWith("trade168:")){
        if(state.room==="izba")openWatch093();else showGoalTarget(find,"stairs");
        return;
      }
      // Highlight the normal interaction; do not jump floors or open a
      // station without the existing authoritative approach/arrival command.
      showGoalTarget(find,state.room==="izba"?"hatch_stand":"workbench");
    }else if(state.room!=="izba"){
      showGoalTarget(find,"stairs");
    }else openWorldMap(gathering160.stops[0]);
  }

  function enterHunt(region:HuntRegion){
    if(busy||!huntState?.regions[region])return;
    if(postBattle161?.homeReady)dismissAdvice161(postBattle161);
    store().setActiveModal("NONE");closeWorldMap();showHunt(region);
  }
  function leaveHunt(){
    showHunt(undefined);void sync();channel.current?.postMessage("sync");
  }
  const canWarmMap=!!state?.done&&state.room==="izba"&&!state.edge&&!openRidge&&!openMire&&!openGrave173&&!openMemory175&&!openStarosta177&&!openShrine178&&!openLeshy179&&!worldMapOpen&&!activeHunt;
  useEffect(()=>foreground&&canWarmMap?scheduleMapWarm():undefined,[foreground,canWarmMap]);
  const firstTrailSoon230=!!state&&!state.done&&!state.edge&&state.stage===3;
  useEffect(()=>{
    const connection=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
    if(!foreground||!firstTrailSoon230||connection?.saveData||/2g/.test(connection?.effectiveType??""))return;
    return warmFirstTrail230();
  },[foreground,firstTrailSoon230]);
  useEffect(()=>{
    if(mireScreen==="returned"&&!state?.mireStory?.mustResume)showMireScreen(undefined);
  },[mireScreen,state?.mireStory?.mustResume]);
  useEffect(()=>{
    if(openMire){
      store().setActiveModal("NONE");showMireTalk(false);showReturned(undefined);closeWorldMap();showBed(false);
    }
  },[openMire]);
  const enterMire=()=>{if(!busy&&state?.mireStory?.canOpen){if(postBattle161?.homeReady)dismissAdvice161(postBattle161);showMireScreen("open");}};
  const leaveMire=()=>{
    showMireScreen("returned");void sync();channel.current?.postMessage("sync");
  };
  const talk=opening?undefined:state?.dialogue;
  function showGoalTarget(selector:string,fixture?:string,fallback?:string){
    requestAnimationFrame(()=>{
      const view=sceneRoot.current;
      const candidates=view?.querySelectorAll<HTMLButtonElement>(selector);
      const target=(candidates&&Array.from(candidates).find(n=>!n.disabled&&(!fixture||n.dataset.goalFixture141===fixture)))??
        (fallback?view?.querySelector<HTMLButtonElement>(fallback):null);
      if(!target)return;
      target.classList.add("goal141-highlight");
      target.addEventListener("blur",()=>target.classList.remove("goal141-highlight"),{once:true});
      if(target.closest(".story-panel,.travel094-actions"))target.scrollIntoView({block:"nearest"});
      target.focus({preventScroll:true});
    });
  }
  latestFollowGoal.current=()=>{
    if(!followable||busy||walking)return;
    const goal=followable;
    switch(goal.kind){
     case "map":openWorldMap(goal.mapId);break;
     case "floor176":
     case "floor174":
     case "floor172":
      if(goal.target==="elder")showGoalTarget("button[data-resident124=elder]");
      else showGoalTarget("button[data-goal-fixture141]",goal.target);
      break;
     case "elder":showMireTalk(true);break;
     case "mire":enterMire();break;
     case "ridge":enterRidge();break;
     case "rune193":
      if(goal.mapId==="REG_045_ROOT_RIFT")openWorldMap(goal.mapId);
      else if(state?.runeStory?.canOpen)enterRune193();
      else if(goal.target)showGoalTarget("button[data-goal-fixture141]",goal.target);
      break;
     case "leshy179":
      if(goal.mapId==="REG_045_SHATTERED_IDOL_SHRINE")openWorldMap(goal.mapId);
      else if(state?.leshyStory?.canOpen)enterLeshy179();
      else if(goal.target)showGoalTarget("button[data-goal-fixture141]",goal.target);
      break;
     case "shrine178":
      if(goal.mapId==="REG_045_SHATTERED_IDOL_SHRINE")openWorldMap(goal.mapId);
      else if(state?.shrineStory?.canOpen)enterShrine178();
      else if(goal.target)showGoalTarget("button[data-goal-fixture141]",goal.target);
      break;
     case "starosta177":
      if(goal.mapId==="REG_045_STONE_MEZHA")openWorldMap(goal.mapId);
      else if(state?.starostaStory?.canOpen)enterStarosta177();
      else if(goal.target)showGoalTarget("button[data-goal-fixture141]",goal.target);
      break;
     case "memory175":
      if(goal.mapId==="REG_045_STONE_MEZHA")openWorldMap(goal.mapId);
      else if(state?.memoryStory?.canOpen)enterMemory175();
      else if(goal.target)showGoalTarget("button[data-goal-fixture141]",goal.target);
      break;
     case "grave173":
      if(goal.mapId==="REG_045_ABANDONED_GRAVEYARD")openWorldMap(goal.mapId);
      else enterGrave173();
      break;
     case "bed":void command("bed_open");break;
     case "fixture":
      if(journal)read(false);
      if(goal.target)showGoalTarget("button[data-goal-fixture141]",goal.target);
      else showGoalTarget("footer button.primary");
      break;
     case "dialogue":
      if(journal)read(false);
      showGoalTarget("[data-goal-dialogue141] button");break;
     case "trail":
      showGoalTarget(goal.target?`button[data-journey-action="${goal.target}"]:not([disabled])`:".trail-choices button:not([disabled])",
        undefined,".trails button:not([disabled]),.travel094-exits button:not([disabled]),.forest .journey-choice:not([disabled])");
      break;
    }
  };
  async function openReturnBackpack(){
    const revision=returned?.revision;
    const pendingReturn=returning.current;
    if(pendingReturn&&pendingReturn.revision===revision)await pendingReturn.result.catch(()=>undefined);
    if(revision===undefined||returnReadAt.current!==revision){
      // E.g. an old persisted receipt opened in a later session.
      const controller=new AbortController();
      const timeout=window.setTimeout(()=>controller.abort(),5000);
      try{
        const fresh=await gameApi.getSnapshot(token,controller.signal);
        store().publishSnapshot223(fresh);
      }catch{
        store().showToast("Не удалось обновить сумку. Проверьте связь и попробуйте ещё раз.");
        return;
      }finally{window.clearTimeout(timeout);}
    }
    closeReturn163();
    store().setActiveModal("BAG");
  }
  const gear=player.inventory.filter(i=>i.equipped_slot && i.durability>0);
  const kit={weapon:gear.some(i=>i.category==="WEAPON"&&i.template_code!=="knotted_cudgel"),armor:gear.some(i=>i.category==="ARMOR"&&i.template_code!=="ridge_wind_cloak")};
  const recoveryBlock=state?.recover?"Сначала восстановись у печи.":player.status!=="IDLE"?"Сначала заверши текущее дело.":"";
  const warnings=[
    state?.fever?"Лихорадка: расход сил на действия +25%.":"",
    state?.alarm?"Пепельный звон: на погосте опаснее.":"",
    state?.poison?"Яд: действия дороже на 1.":"",
  ].filter(Boolean);
  const primary=(id:string,label:string,act:()=>void):MapAction=>({id,label,action:act});
  const bedAction=()=>primary("return-to-bed","К лежанке",()=>{closeWorldMap();void command("bed_open")});
  const roads=state?.roads;
  const destinations:MapDestination[]=[];
  if(worldMapOpen&&firstRoad){
    const trail=world093Trails.overgrown_edge;
    destinations.push({id:trail.id,discovered:true,title:"Заросшая опушка",label:trail.label,
      point:{x:trail.x,y:trail.y,object:trail.art},image:trail.cardArt,intro:trail.short,
      details:[state.stage===3?"У старой дороги остались следы телеги старосты. По пути пригодятся сухой сук и лыко для первого оружия.":"За порогом — знакомая тропа. Собери припасы и вернись к очагу."],
      goal:storyMapId===trail.id,side:true,via:trail.via,primary:primary("depart-first142","Отправиться в путь",()=>void command("depart"))});
  }
  if(worldMapOpen && state && roads && !firstRoad) {
    const storyPoint=storyMapId;
    for(const area of ["mire","ridge"] as const){
      if(state.initialRoute224)continue;
      const art=world093StoryArt[area];
      const open=area==="mire"?!!state.mireStory?.canOpen:!!state.ridgeStory?.canOpen;
      const prereq=area==="mire"?"Завершить поручение Борислава у старой гати":"Завершить расследование в Топи и доложить Бориславу";
      const inquiry=area==="mire"&&open?state.chronicleBook?.chapter145?.current:undefined;
      if(!open&&!(area==="mire"?huntState?.regions.mire:huntState?.regions.ridge))continue;
      destinations.push({id:art.id,discovered:true,title:art.label,goal:storyPoint===art.id,image:art.cardArt,via:art.via,
        ...(inquiry?{intro:`Дело ${inquiry.number}/8 · ${inquiry.title}`,details:[inquiry.summary]}:{}),
        marshPoints:area==="mire"?state.chronicleBook?.mire146?.points:undefined,
        requirements:open?[{label:prereq,met:true}]:undefined});
    }
    roads.regions.forEach((place,index)=>{
      if(state.initialRoute224&&place.name!=="Чернолесье")return;
      const art=world093Routes[place.name]??{id:"road-"+index,label:place.name,x:.34+(index%3)*.15,y:.24+(index%5)*.11,
        art:"/assets/world078-private/world_map_marker_available.webp",cardArt:"/assets/0510/forest.jpg",
        short:"Неизведанная дорога долины.",via:"shelter"};
      const need=gearNeed(place,kit);
      const legacyMire=place.name==="Гнилая топь" && state.mire?.stage==="prepare";
      const frontier=Boolean(place.lock);
      const graveChapter=art.id==="REG_045_ABANDONED_GRAVEYARD"&&!!state.graveStory?.canOpen;
      const runeChapter=art.id==="REG_045_ROOT_RIFT"&&goal?.kind==="rune193"&&goal.mapId===art.id&&!!state.runeStory?.canOpen;
      const leshyChapter=art.id==="REG_045_SHATTERED_IDOL_SHRINE"&&goal?.kind==="leshy179"&&goal.mapId===art.id&&!!state.leshyStory?.canOpen;
      const shrineChapter=art.id==="REG_045_SHATTERED_IDOL_SHRINE"&&goal?.kind==="shrine178"&&goal.mapId===art.id&&!!state.shrineStory?.canOpen;
      const starostaChapter=art.id==="REG_045_STONE_MEZHA"&&goal?.kind==="starosta177"&&goal.mapId===art.id&&!!state.starostaStory?.canOpen;
      const memoryChapter=art.id==="REG_045_STONE_MEZHA"&&goal?.kind==="memory175"&&goal.mapId===art.id&&!!state.memoryStory?.canOpen;
      const storyKnown=legacyMire||graveChapter||runeChapter||leshyChapter||shrineChapter||starostaChapter||memoryChapter;
      if(!regularMapDiscovered220(place.lock,storyKnown))return;
      const locked=place.lock?(storyKnown?"Обычная экспедиция пока закрыта. Личный сюжетный путь доступен отдельно.":"Маршрут пока закрыт."):recoveryBlock||need;
      const canEquip=!place.lock && !recoveryBlock && need;
      const depart=(mode:number)=>void command("depart:road:"+(place.routeIndex??index)+":"+mode);
      // A duration changes the existing route mode, not which encounter is
      // offered. Never project the server's old "story" format or future step
      // counts into the card. Actual story admission stays on the server.
      const travelDurations=locked?undefined:roadDurations065(roads.formats.length).map(d=>({...d,action:()=>depart(d.mode)}));
      const gatherAction=(state.initialRoute224||roads.knownTrails?.includes("overgrown_edge"))&&art.id==="REG_045_BLACKWOODS"&&!recoveryBlock&&player.stamina>=7
        ?primary("depart-gather224","Собрать припасы",()=>void command("depart:overgrown_edge")):undefined;
      // Map hints describe only the already admitted place, not its later prerequisite targets.
      const herePurpose:Record<string,string>={
        REG_045_ABANDONED_GRAVEYARD:"Поищи старые межевые следы и материалы для ремесла.",
        REG_045_STONE_MEZHA:"Исследуй старые межевые знаки и насечки на камнях.",
        REG_045_SHATTERED_IDOL_SHRINE:"Исследуй каменное основание и старые межевые знаки.",
      };
      const details=[
        frontier?undefined:(herePurpose[art.id]??place.purpose), ...warnings,
        ...(frontier?[]:(place.hints??[])),
        legacyMire?"Проверь межевую сваю. Можно идти без редкого снаряжения, но свет и целая обувь помогут.":"",
        ...(legacyMire?["Оружие, обувь и свет лучше проверить перед выходом."]:[]),
      ].filter((line):line is string=>!!line);
      destinations.push({
        id:art.id,discovered:true,title:state.initialRoute224&&place.name==="Чернолесье"?"Чернолесье · Заросшая опушка":place.name,label:art.label,point:{x:art.x,y:art.y,object:art.art},image:art.cardArt,
        intro:legacyMire&&state.chronicleBook?.chapter145?.current
          ?`Дело ${state.chronicleBook.chapter145.current.number}/8 · ${state.chronicleBook.chapter145.current.title}`:art.short,
        marshPoints:place.name==="Гнилая топь"?state.chronicleBook?.mire146?.points:undefined,
        danger:frontier?undefined:"Опасность "+place.tier+"/4",enemy:frontier?undefined:place.enemy,loot:frontier?undefined:place.loot,locked,details,
        requirements:frontier?undefined:routeRequirements141(place,roads.completed,kit),
        goal:storyPoint===art.id, side:!place.main,via:state.initialRoute224?"shelter":art.via,
        storyAction:legacyMire&&!recoveryBlock?primary("depart-mire-legacy","Выйти к старой гати",()=>void command("depart:mire")):runeChapter?primary("open-rune193","Ключ без замка · основная история",enterRune193):leshyChapter?primary("open-leshy179","Леший-Костолом · основная история",enterLeshy179):shrineChapter?primary("open-shrine178","Капище забытых имён · основная история",enterShrine178):starostaChapter?primary("open-starosta177","Тот, кто запер двери · основная история",enterStarosta177):memoryChapter?primary("open-memory175","Чужая память · основная история",enterMemory175):graveChapter?primary("open-grave173","Железо погоста · основная история",enterGrave173):undefined,
        primary:canEquip?primary("equip-for-road",kit.weapon?"Надеть броню":"Надеть оружие",prepareKit)
          :place.lock?undefined:state.recover?bedAction():locked?undefined:primary("depart-road","Отправиться в путь",()=>depart(0)),travelDurations,gatherAction,
      });
    });
    for(const [index,[id,title]] of areas.entries()){
      if(state.initialRoute224||(roads.knownTrails&&id==="overgrown_edge"))continue;
      const art=world093Trails[id];
      if(!art)continue;
      if(roads.knownTrails&&!roads.knownTrails.includes(id)&&!(id==="rotting_marsh"&&house.short_mire_174)&&!(id==="burnt_graveyard"&&house.short_graveyard_176))continue;
      if(!trailMapDiscovered220(index,house.season_chapter,id,!!house.short_mire_174,!!house.short_graveyard_176))continue;
      const locked=recoveryBlock||(player.stamina<7?"Нужно хотя бы 7 сил.":"");
      const raid=id==="burnt_graveyard"?"Жаровник":id==="ancient_sanctum"?"Леший-Костолом":undefined;
      destinations.push({
        id,discovered:true,title:id==="rotting_marsh"?"Ближняя тропа в Гнилую топь":title,label:art.label,point:{x:art.x,y:art.y,object:art.art},image:art.cardArt,intro:art.short,
        danger:"Опасность зависит от события",loot:world093TrailLoot[id],locked,side:true,via:art.via,
        details:[...warnings,...(raid?["Ночной рейд: Община → Дозор → Рейд."]:[])],
        primary:(state.recover||player.stamina<7)?bedAction():locked?undefined:primary("depart-side",id==="overgrown_edge"?"Собрать припасы":"Отправиться в путь",()=>void command("depart:"+id)),
        alternatives:raid&&phase==="NIGHT"?[primary("raid:"+id,"Ночной рейд",()=>{closeWorldMap();openWatch093()})]:[],
      });
    }
  }
  // Some legacy/low-tier communities do not project this regular road at all.
  // Show its real art and position only for an admitted personal chapter;
  // never create a generic departure button or expose regular-route loot.
  const shrineRouteArt=world093Routes["Капище расколотого Идола"];
  if(worldMapOpen&&state?.room==="izba"&&!state.initialRoute224&&!state.edge&&((state.shrineStory?.canOpen&&goal?.kind==="shrine178")||(state.leshyStory?.canOpen&&goal?.kind==="leshy179"))&&goal.mapId===shrineRouteArt.id&&!destinations.some(stop=>stop.id===shrineRouteArt.id)){
    destinations.push({id:shrineRouteArt.id,discovered:true,title:shrineRouteArt.label,label:shrineRouteArt.label,
      point:{x:shrineRouteArt.x,y:shrineRouteArt.y,object:shrineRouteArt.art},image:shrineRouteArt.cardArt,
      goal:true,side:false,via:shrineRouteArt.via,intro:"След старосты привёл к личному расследованию.",
      locked:"Обычная экспедиция пока закрыта. Личный сюжетный путь доступен отдельно.",
      storyAction:goal.kind==="leshy179"?primary("open-leshy179","Леший-Костолом · основная история",enterLeshy179):primary("open-shrine178","Капище забытых имён · основная история",enterShrine178)});
  }
  const runeRouteArt=world093Routes["Разлом под корнями"];
  if(worldMapOpen&&state?.room==="izba"&&!state.initialRoute224&&!state.edge&&state.runeStory?.canOpen&&goal?.kind==="rune193"&&goal.mapId===runeRouteArt.id&&!destinations.some(stop=>stop.id===runeRouteArt.id)){
    destinations.push({id:runeRouteArt.id,discovered:true,title:runeRouteArt.label,label:runeRouteArt.label,
      point:{x:runeRouteArt.x,y:runeRouteArt.y,object:runeRouteArt.art},image:runeRouteArt.cardArt,
      goal:true,side:false,via:runeRouteArt.via,intro:"След поверки ведёт к Разлому.",
      locked:"Обычная экспедиция пока закрыта. Личный сюжетный путь доступен отдельно.",
      storyAction:primary("open-rune193","Ключ без замка · основная история",enterRune193)});
  }
  const atResidents=state?.done&&state.room==="izba"&&!state.edge&&!worldMapOpen&&!returned&&panel==="NONE"&&!bedOpen&&!floorPanel172&&!floorStation172&&!floorPanel174&&!floorStation174&&!floorPanel176&&!floorStation176&&!floorPanel194&&!mireTalk&&!mireScreen&&!ridgeScreen&&!graveScreen&&!memoryScreen&&!starostaScreen&&!shrineScreen&&!leshyScreen&&!runeScreen&&!huntRegion;
  const resident=atResidents?state.residents124?.find(row=>row.id===residentTalk):undefined;
  const buffyAtHome245=!!atResidents&&!resident&&!journal&&!kitView&&!firstBenchLesson220&&!hearthBeat225&&foreground;
  const buffy245=buffyAtHome245?house.buffy245:undefined;
  const buffyOffer245=buffyAtHome245?state?.buffy245Offer:undefined;
  // One generic, non-spoiler home backdrop, only when a genuine offer is visible.
  React.useEffect(()=>{if(!buffyAtHome245||!state?.home341Offer)return;const image=new Image();image.src=contentAsset147("/assets/01_izba_day.jpg");},[buffyAtHome245,state?.home341Offer?.id]);
  const showBuffyWindow245=buffyOpen245&&!!buffy245;
  const quietBuffy245=!!state?.edge?.buffyHut245||showBuffyWindow245;
  React.useLayoutEffect(()=>{onQuietBuffy245?.(quietBuffy245);return()=>onQuietBuffy245?.(false)},[quietBuffy245,onQuietBuffy245]);
  useEffect(()=>{if(!buffyAtHome245||!buffy245)setBuffyOpen245(false);},[buffyAtHome245,!!buffy245]);
  useBuffyPoseRefresh245(buffy245,buffyAtHome245,catServerTime);
  function startBuffy245(offer:BuffyOffer245){
    if(busy||walking||!buffyAtHome245||offer.id!==buffyOffer245?.id)return;
    setBuffyOpen245(false);void command(offer.id);
  }
  useEffect(()=>{
    if(residentTalk&&!resident)showResidentTalk(undefined);
  },[residentTalk,resident]);
  const coopEnabled=useCoop156(s=>s.enabled);
  const fieldRegion=state?.done&&!state.edge?.enemy&&!state.edge?.buffyHut245 ? state?.edge?.regionId??state?.edge?.area : undefined;
  const journeyRegion=state?.done&&state.edge&&!state.edge.buffyHut245?(state.edge.regionId??state.edge.area??"overgrown_edge"):undefined;
  const journeyMap:JourneyMap163|undefined=readOnlyJourneyMap&&journeyRegion&&state?.edge?{
    currentId:journeyRegion,region:state.edge.title??routeArt163(journeyRegion)?.label??"Текущий поход",
    visited:state.edge.visited,mapVisited163:state.edge.mapVisited163,paths:state.edge.paths,landmarks:state.edge.marsh146?.points,
    event:state.edge.event,goal:localGoal,bag:state.edge.bag,
    progress:!state.edge.mire&&state.edge.limit&&state.edge.solved!==undefined?{value:state.edge.solved,max:state.edge.limit}:undefined
  }:undefined;
  if(worldMapOpen&&journeyMap){
    for(const id of knownJourneyStops163(journeyMap)){
      if(id==="shelter"||destinations.some(stop=>stop.id===id))continue;
      const art=routeArt163(id);
      // A server-confirmed region with no art may still be read, but must
      // not be assigned fabricated coordinates. Keep the current textual card.
      if(!art&&id!==journeyMap.currentId)continue;
      destinations.push({id,discovered:true,title:id===journeyMap.currentId?journeyMap.region:journeyMap.paths?.find(path=>path.regionId===id)?.name??art!.label,
       label:art?.label,point:art?{x:art.x,y:art.y,object:art.range==="story"?undefined:art.art}:undefined,image:art?.cardArt,intro:art?.short,side:art?.range==="trail"});
    }
  }

  // While away the authoritative snapshot intentionally has no departure
  // plan. Add only the current route, not gates or undiscovered destinations.
  if(worldMapOpen&&fieldRegion&&!destinations.some(stop=>stop.id===fieldRegion)){
    const activeArt=[...Object.values(world093Routes),...Object.values(world093Trails)]
      .find(art=>art.id===fieldRegion);
    if(activeArt)destinations.push({id:fieldRegion,discovered:true,title:state?.edge?.title??activeArt.label,
      label:activeArt.label,point:{x:activeArt.x,y:activeArt.y,object:activeArt.art},
      image:activeArt.cardArt,intro:activeArt.short,side:activeArt.range==="trail",via:activeArt.via});
  }
  const coopArea=openGrave173||openMemory175||openStarosta177||openShrine178||openLeshy179?undefined:openRidge?"belltower":openMire?"swamp_gate":fieldRegion??(state?.done&&!state.edge&&!activeHunt?"shelter":undefined);
  useEffect(()=>{if(coopEnabled&&coopArea)void refreshCoop156(token,false,true);},[coopArea,coopEnabled,token]);
  const mapVisible=Boolean(!spirit153&&worldMapOpen&&(state?.done||firstRoad)&&(!state?.edge||journeyMap||coopEnabled&&fieldRegion)&&!openRidge&&!openMire&&!openGrave173&&!openMemory175&&!openStarosta177&&!openShrine178&&!openLeshy179&&!activeHunt);
  // One bounded renderer per player shell. Park it across both road and hunt;
  // rebuilding the context during each trip can block the same UI thread.
  const withMap=(screen:React.ReactNode)=><>{worldMapMounted&&<Suspense fallback={mapVisible?<div className="story-error" role="status">Открываем карту…</div>:null}>
      <ParkedWorldMap key={player.id} preparation261Enabled={preparation261Enabled&&!sleeping251} visible={mapVisible} browseRegion={journeyMap?.currentId??fieldRegion} journey={journeyMap} firstRoute={firstRoad||!!state?.initialRoute224&&!state.edge} token={token} home={closeWorldMap} busy={busy} conditions={conditions}
        storyGoal={storyMapId} storyObjective={goal} destinations={destinations} selected={worldSelection} onSelect={selectWorld}
        departureNotice={mapDepartureError065?.stop===worldSelection?mapDepartureError065?.text:undefined}
        trackedStops={gathering160.stops}
        hunt={{mire:huntState?.regions.mire?()=>enterHunt("mire"):undefined,ridge:huntState?.regions.ridge?()=>enterHunt("ridge"):undefined}}
        prepareGear={prepareGear}
        mire={{open:!!state?.mireStory?.canOpen,reopen:state?.mireStory?.mustResume,action:()=>{closeWorldMap();enterMire();}}}
        ridge={{open:!!state?.ridgeStory?.canOpen,reopen:state?.ridgeStory?.mustResume,action:()=>{closeWorldMap();enterRidge();}}}/>
    </Suspense>}{screen}
      {cardFeedback708?.victory&&cardFeedback708.revision===state?.revision&&
        <div key={cardFeedback708.revision} className="card708-defeatmark" data-card-defeat708="committed" aria-hidden="true">{(()=>{const defeated=ambientFrame708(cardFeedback708.victory?.enemyName,true,"defeated");return defeated?<img className="card708-defeated-art" src={defeated.url} alt="" onError={e=>e.currentTarget.hidden=true}/>:null;})()}Путь свободен<b>{cardFeedback708.victory.enemyName} · повержен</b></div>}
    </>;
  if(openingIntro224&&state?.intro224)return withMap(<RescuePrologue224 key={player.id} viewer={player.id} intro={state.intro224}
    busy={busy} error={error} prepareNext={()=>warmCreation230(player.id,state.presets??[])} onRetry={()=>void sync()} onComplete={()=>void command("intro224_seen")}/>);
  if(state?.presets?.length)return withMap(<HeroCreation viewer={state.intro224?player.id:undefined} key={player.id} presets={state.presets} origins={state.origins??[]}
    intro={state.intro} initialName={player.name} busy={busy} error={error} retry={()=>void sync()}
    confirm={(id,draft)=>void command(id,undefined,draft)}/>);
  if(openRune193)return withMap(<Suspense fallback={<p role="status">Сверяем записи в Разломе…</p>}><GraveyardEntry173 key={"rune193:"+player.id} chapter="rune" token={token}
    onClose={leaveRune193} forced={forceRune193} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  if(openLeshy179)return withMap(<Suspense fallback={<p role="status">Сверяем следы хозяина леса…</p>}><GraveyardEntry173 key={"leshy179:"+player.id} chapter="leshy" token={token}
    onClose={leaveLeshy179} forced={forceLeshy179} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  if(openShrine178)return withMap(<Suspense fallback={<p role="status">Сверяем записи у Капища…</p>}><GraveyardEntry173 key={"shrine178:"+player.id} chapter="shrine" token={token}
    onClose={leaveShrine178} forced={forceShrine178} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  const roadVitals=roadVitals227(state,player);
  if(openStarosta177)return withMap(<Suspense fallback={<p role="status">Сверяем следы старосты…</p>}><GraveyardEntry173 key={"starosta177:"+player.id} chapter="starosta" token={token}
    onClose={leaveStarosta177} forced={forceStarosta177} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  if(openMemory175)return withMap(<Suspense fallback={<p role="status">Сверяем записи о памяти…</p>}><GraveyardEntry173 key={"memory175:"+player.id} chapter="memory" token={token}
    onClose={leaveMemory175} forced={forceMemory175} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  if(openGrave173)return withMap(<Suspense fallback={<p role="status">Открываем записи погоста…</p>}><GraveyardEntry173 key={player.id} token={token}
    onClose={leaveGrave173} forced={forceGrave173} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  if(openRidge)return withMap(<Suspense fallback={<p role="status">Открываем тропу…</p>}><RidgeEntry key={player.id} token={token} onClose={leaveRidge} forced={forceRidge} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/></Suspense>);
  if(openMire)return withMap(<MireEntry key={player.id} viewerId={player.id} token={token} onClose={leaveMire} forced={forceMire} heroPreset={player.appearance?.preset??state?.preset??fallbackPreset}/>);
  if(activeHunt)return withMap(<Suspense fallback={<p role="status">Ищем охотничью тропу…</p>}><Hunt key={player.id} token={token}
    region={activeHunt} preset={player.appearance?.preset??state?.preset??fallbackPreset} initial={huntState} onChange={saveHunt} onClose={leaveHunt}/></Suspense>);
  if(state?.edge?.card431)return withMap(<Suspense fallback={<p role="status">Открываем закреплённый бой…</p>}><RoadCard431 v={state.edge.card431} revision={state.revision} busy={busy||cardRecovery538} notice={error||state.edge.notice} send={action=>void command(action)} sync={recoverCard538} feedback={cardFeedback708}/></Suspense>);
  if(state?.edge&&(fighting143(state.done,state.stage,state.edge)||
    (!state.done&&state.stage===3&&state.edge.shishigaOutcome143&&dismissedDuel143!==state.revision))){
    const edge=state.edge;
    const preset=player.appearance?.preset??state.preset??fallbackPreset;
    const context={edge,busy,send:command,guidance:firstSteps&&!guideOff};
    // Keep the old functional controls if the lazy scene bundle is still loading.
    return withMap(<Suspense fallback={<main className="tma-shell hearth woodland"><Forest {...context}/></main>}>
      <FirstSkirmish {...context} onSync={()=>void sync()} onTrail={()=>dismissDuel143(state.revision)}
        exchange={skirmishExchange143?.revision===state.revision?skirmishExchange143:undefined}
        maxHP={roadVitals.max_hp} maxEnergy={roadVitals.max_stamina} inventory={player.inventory}
        model={preset.startsWith("preset_f_")?"female":"male"} preset={preset}/>
    </Suspense>);
  }
  // The committed authored illustration is its own backdrop. Park the old
  // regional stage (including its actor/effects) while this art is active.
  const authoredJourneyArt=!!state?.done&&!!state.edge&&!state.edge.enemy&&
    (state.edge.event?validAdventureArt165(state.edge.adventure164?.art165):
      !state.edge.remains155&&validAdventureArt165(state.edge.decisionResult163?.art165));
  const reloadSafe702=!!state?.done&&!state.edge&&adviceAtHome161&&foreground&&!busy&&!walking&&!descending
    &&!gate.current&&!pending.current&&!cardRecovery538&&!sleeping251&&!sharedBusy702&&panel==="NONE"
    &&!worldMapOpen&&!returned&&!bedOpen&&!journal&&!kitView&&!residentTalk&&!mireTalk&&!buffyOpen245&&!hearthBeat225
    &&!floorPanel172&&!floorStation172&&!floorPanel174&&!floorStation174&&!floorPanel176&&!floorStation176&&!floorPanel194
    &&!firstBenchLesson220&&player.status==="IDLE"&&player.in_home===true&&!player.on_road;
  return withMap(<main ref={sceneRoot} data-first-steps142={firstSteps||undefined} data-first-evening224={state?.firstEvening224||undefined} data-first-action142={firstSteps?state?.action:undefined} aria-busy={busy} data-outer-part={state?.done?conditions?.part:undefined} style={!state?.done&&state?.edge?.scene ? {"--landscape":"url(/assets/042/bg_"+state.edge.scene+".webp)"} as React.CSSProperties : undefined} className={"tma-shell hearth"+(state?.edge?" woodland":"")+(state?.edge&&state.done?" active-travel081":"")}>
    {roomArt217Enabled&&state&&!state.done&&state.edge&&<JourneyStage intro217 land="forest" scene={state.edge.scene}
      preset={player.appearance?.preset??state.preset??fallbackPreset} inventory={player.inventory}
      phase={state.edge.phase} hp={state.edge.hp} revision={state.revision} covered={!foreground||worldMapOpen||panel!=="NONE"}
      introCart217={state.edge.visited.length===0||state.edge.event?.id==="overturned_cart_shishiga"}
      move={busy&&!state.edge.event&&!state.edge.enemy}/>}
    {state?.done&&<RecentJourneyStage148 key={player.id} current={state.edge&&!state.edge.buffyHut245&&!authoredJourneyArt?{
      conditions:state.edge.mire?undefined:conditions,land:edgeLand(state.edge.area,state.edge.mire,state.edge.road,state.edge.regionId),
      region221:state.edge.road&&!state.edge.mire&&!state.edge.event&&!state.edge.enemy?state.edge.regionId:undefined,
      scene:state.edge.scene,preset:player.appearance?.preset??state.preset??fallbackPreset,phase:state.edge.phase,
      kit:state.travelKit182,hp:state.edge.hp,revision:state.revision,covered:worldMapOpen||panel!=="NONE",
      walkKey:JSON.stringify([state.edge.regionId,state.edge.area,state.edge.step,state.edge.visited]),
      move:busy&&!state.edge.event&&!state.edge.enemy,
    }:undefined}/>}
    {hearthBeat225&&<HearthBeat225 kind={hearthBeat225} onClose={()=>setHearthBeat225(undefined)}/>}
    {state && !state.edge && <LivingWorldStage asleep251={sleeping251} covered={showBuffyWindow245||!!hearthBeat225||!foreground||worldMapOpen||panel!=="NONE"||!!returned||bedOpen||!!resident||mireTalk||!!kitView||!!firstBenchLesson220||!!floorPanel172||!!floorStation172||!!floorPanel174||!!floorStation174||!!floorPanel176||!!floorStation176||!!floorPanel194} descending={descending} chestOpen={panel==="CHEST"} fire={house.hearth?.intensity??house.hearth?.state} tutorialFire224={!state.done?state.personalStove224?.toLowerCase():undefined} broken={house.door_hp===0} spirit={spirit153} self={player.id} {...state} target={opening?"stove":concise?.target??state.target} label={opening?"Подойти к печи":concise?.label??state.label}
      storage648={state.storage648} storage648Token={state.room==="storage_648"?token:undefined} onStorage648={async(slot,point)=>{
        if(!state.done||state.room!=="storage_648"||busy||walking||sleeping251||panel!=="NONE"||gate.current)return;
        await command("walk",point);
        const me=useGameStore.getState().snapshot?.me;
        if(me?.id===player.id&&me.room_location===state.room&&Math.hypot(me.pos_x*540-point[0],me.pos_y*960-point[1])<=4){
          setStorage630Intent(player.id,slot);store().setActiveModal("PERSONAL_STORAGE612");
        }
      }}
      floor194={floor194} onFloorGate194={()=>{if(!floor194?.enabled)return;if(floor194.eligible)void command("floor194:inspect");else setFloorPanel194("gate");}}
      floor176={floor176} floorTarget176={goal?.kind==="floor176"||goal?.kind==="starosta177"&&state.room==="herbalist_4"?goal.target:undefined} herbalistEffect176={herbalistEffect176}
      onFloorGate176={()=>{if(!floor176?.enabled)return;if(floor176.eligible&&floor176.briefed)void command("floor176:inspect");else setFloorPanel176("gate");}}
      floor174={floor174} floorTarget174={goal?.kind==="floor174"||goal?.kind==="starosta177"&&state.room==="smeltery_3"?goal.target:undefined} forgeEffect174={forgeEffect174}
      onFloorGate174={()=>{if(!floor174?.enabled)return;if(floor174.eligible&&floor174.briefed)void command("floor174:inspect");else setFloorPanel174("gate");}}
      floor172={floor172} floorTarget172={goal?.kind==="floor172"||goal?.kind==="starosta177"&&state.room==="butchery_2"?goal.target:undefined}
      onFloorGate172={()=>{if(!floor172?.enabled)return;if(floor172.eligible&&floor172.briefed)void command("floor172:mark");else setFloorPanel172("gate");}}
      guideHidden={firstSteps&&guideOff} interactionDisabled={sleeping251||(firstSteps||state.room==="sanctum_5"||state.room==="herbalist_4"||state.room==="smeltery_3"||state.room==="butchery_2"||(!!floor172?.enabled&&state.room==="cellar_1")||state.room==="storage_648")&&(busy||walking)} hero={hero} walking={walking&&!sleeping251} move={command} night={state.done?(conditions?conditions.part==="night":phase==="NIGHT"):state.stage===8&&state.nightPhase217!=="dawn"}
      buffy245={buffy245} buffy245Offer={buffyOffer245} buffy245Disabled={busy||walking||sleeping251} onBuffy245={()=>{if(!busy&&!walking&&!sleeping251&&buffy245)setBuffyOpen245(true)}} startBuffy245={startBuffy245}
      visitors={atResidents?state.residents124:undefined}
      greet={atResidents?(id,node)=>{
        if(busy)return;
        residentOpener.current=node;fail("");
        if(id==="elder"&&goal?.kind==="rune193"&&goal.mapId==="shelter"&&state?.runeStory?.canOpen){enterRune193();return;}
        if(id==="elder"&&goal?.kind==="leshy179"&&goal.mapId==="shelter"&&state?.leshyStory?.canOpen){enterLeshy179();return;}
        if(id==="elder"&&goal?.kind==="shrine178"&&goal.mapId==="shelter"&&state?.shrineStory?.canOpen){enterShrine178();return;}
        if(id==="elder"&&goal?.kind==="starosta177"&&goal.mapId==="shelter"&&state?.starostaStory?.canOpen){enterStarosta177();return;}
        if(id==="elder"&&goal?.kind==="memory175"&&goal.mapId==="shelter"&&state?.memoryStory?.canOpen){enterMemory175();return;}
        if(id==="elder"&&goal?.kind==="grave173"&&goal.mapId==="shelter"){enterGrave173();return;}
        if(id==="elder"&&goal?.kind==="floor176"&&goal.target==="elder"){setFloorPanel176("elder");return;}
        if(id==="elder"&&goal?.kind==="floor174"&&goal.target==="elder"){setFloorPanel174("elder");return;}
        if(id==="elder"&&goal?.kind==="floor172"&&goal.target==="elder"){setFloorPanel172("elder");return;}
        if(id==="elder"&&state.mire&&state.mire.stage!=="goal")showMireTalk(true);
        else openResident(id);
      }:undefined}
      campaignElder171={goal?.kind==="rune193"&&goal.target==="elder"||goal?.kind==="elder"||goal?.kind==="leshy179"&&goal.target==="elder"||goal?.kind==="shrine178"&&goal.target==="elder"||goal?.kind==="starosta177"&&goal.target==="elder"||goal?.kind==="memory175"&&goal.target==="elder"||goal?.kind==="grave173"&&goal.mapId==="shelter"||goal?.kind==="floor172"&&goal.target==="elder"||goal?.kind==="floor174"&&goal.target==="elder"||goal?.kind==="floor176"&&goal.target==="elder"}
      elderQuest={Boolean(state.mire && (state.mire.stage!=="goal" || state.mireStory?.canOpen || state.ridgeStory?.canOpen))}
      meetElder={state.done&&state.room==="izba"&&state.mire&&!worldMapOpen&&!returned&&panel==="NONE"&&!bedOpen&&!busy
        ?()=>showMireTalk(true):undefined} interact={interactStory} />}
    {(buffyAtHome245||state?.done&&state.room==="cellar_1"&&!state.edge&&!worldMapOpen&&!returned&&panel==="NONE"&&!journal&&!kitView&&foreground&&!floorPanel172&&!floorStation172&&!floorPanel174&&!floorStation174&&!floorPanel176&&!floorStation176&&!floorPanel194)&&state?.home341Offer&&!sleeping251&&<button type="button" className="fate215-hearth-entry" style={{position:"absolute",zIndex:12,left:"12px",bottom:"180px",maxWidth:"55%",whiteSpace:"normal"}} disabled={busy||walking} onClick={()=>void command(state.home341Offer!.id)}>{state.home341Offer.name}</button>}
    {!(state?.edge&&state.done)&&<header className="hud218-header">
      <SoundSettings reloadSafe702={reloadSafe702}/>{state?.done&&!sleeping251&&<Talk key={player.id}/>}
      <div><small>{state?.done?(player.fate201_enabled===true?<button type="button" className="fate201-open-hero" aria-label="Персонаж" aria-description={player.fate230_progress?.unspent?("Очки развития: "+player.fate230_progress.unspent):undefined} onClick={()=>store().setActiveModal("CHARACTER201")}><span className="hero230-name">Герой: {player.name}</span><FreePoints230 progress={player.fate230_progress}/></button>:player.name):"ПОСЛЕДНИЙ ОЧАГ"}
        {state?.done&&state.room==="izba"&&!state.edge&&!sleeping251&&player.fate215_discovery&&(player.fate201_enabled||player.fate201_tale_saved)&&
         <button type="button" className="fate215-hearth-entry" data-fate215-open
          onClick={()=>store().setActiveModal("TALE201")} aria-label={player.fate201_tale_active?"Продолжить предание":"Встреченные предания"}>
          {player.fate201_tale_active?"Продолжить предание":"Предания"+(player.fate215_known?" · "+player.fate215_known:"")}
         </button>}</small>
        <h2>{state?.edge?.title || (state?.edge?"Заросшая опушка":state?.title)}</h2>{state?.firstEvening224&&!state.done&&saved224===state.revision&&<span className="first224-saved" role="status">✓ Сохранено</span>}
        {(state?.done || state?.edge||state?.firstEvening224&&state.flags.includes("stove_lit"))?<div className="vitals hud218-vitals" aria-label="Состояние героя">
          <div className="hud218-meter-row">
            <Gauge type="heart" value={roadVitals.hp} max={roadVitals.max_hp}/>
            <Gauge type="energy" value={roadVitals.stamina} max={roadVitals.max_stamina}/>
          </div>
          <div className="hud218-condition-row">
            <span className="hud218-period" data-hud218-time>{state.done&&conditions?<>{partLabel130[conditions.part]}<WorldBadge130 conditions={conditions} location="cabin"/></>:(state.edge?.phase?.toUpperCase() ?? phase)==="DAY"?"День":"Ночь"}</span>
            <SparksHud cabin={state.room==="izba"&&!state.edge&&!sleeping251} explain={!state.done&&state.dialogueId142==="node_key_riddle"}/>
            {state.done&&state.room==="izba"&&!state.edge&&!sleeping251&&cellarOpen702&&panel==="NONE"&&!worldMapOpen&&!returned&&!journal&&!kitView&&<RailEntry702 className="kit702-short-stairs" disabled={busy||walking} onClick={()=>void command("down")} aria-label="Спуститься в клеть">В клеть ↓</RailEntry702>}
          </div>
        </div>:state&&<SparksHud cabin={state.room==="izba"&&!state.edge&&!sleeping251} explain={state.dialogueId142==="node_key_riddle"}/>}
      </div>
      {state && !state.done && !state.edge && <button onClick={()=>{store().clearToast();setKitView(undefined);if(journal)read(false);else if(campaign){requestRecords141(player.id);store().setActiveModal("CHRONICLE");}else read(true);}}>{journal?"Назад":"Летопись"}</button>}
      {(goal||campaign)&&!sleeping251&&!spirit153&&panel==="NONE"&&!worldMapOpen&&!bedOpen&&!floorPanel172&&!floorStation172&&!floorPanel174&&!floorStation174&&!floorPanel176&&!floorStation176&&!floorPanel194&&!mireTalk&&!resident&&!returned&&!journal&&!kitView&&
        <Goal141 goal={state?.edge?localGoal:goal} campaign={campaign} announcement={state?.edge?undefined:campaignNews} compact={!!state?.edge} walking={walking} onDetails={openCampaign} disabled={busy||walking} onFollow={()=>latestFollowGoal.current()}/>}
      {state?.done&&!state.edge&&!sleeping251&&!spirit153&&panel==="NONE"&&!worldMapOpen&&!bedOpen&&!floorPanel172&&!floorStation172&&!floorPanel174&&!floorStation174&&!floorPanel176&&!floorStation176&&!floorPanel194&&!mireTalk&&!resident&&!returned&&!journal&&!kitView&&gathering160.tracked&&
        <RecipeGoal160 tracked={gathering160.tracked} collected={gathering160.progress.collected} quantity={gathering160.progress.quantity}
          complete={gathering160.progress.complete} disabled={busy||walking} onFollow={followGather160}/>}
      {postBattlePanel161&&!sleeping251&&panel==="NONE"&&!worldMapOpen&&!bedOpen&&!floorPanel172&&!floorStation172&&!floorPanel174&&!floorStation174&&!floorPanel176&&!floorStation176&&!floorPanel194&&!mireTalk&&!resident&&!returned&&!journal&&!kitView&&postBattlePanel161}
    </header>}

    {firstBenchLesson220&&!state?.done&&!state?.flags.includes("first_weapon_crafted")&&panel==="NONE"&&createPortal(<FirstWorkbenchWindow220 craft={state?.craft224} busy={busy||walking} initialDetails={guideOff} onClose={()=>setFirstBenchLesson220(undefined)} onCraft={()=>void command(firstBenchLesson220)}/>,document.body)}
    {floorPanel194&&floor194?.enabled&&panel==="NONE"&&<SanctumPanel194 mode={floorPanel194} data={floor194} token={token} busy={busy||walking} close={()=>setFloorPanel194(undefined)} send={(action,quote,debitConfirm)=>void command(action,undefined,undefined,quote,debitConfirm)}/>}
    {floorPanel176&&floor176?.enabled&&panel==="NONE"&&<HerbalistPanel176 mode={floorPanel176} data={floor176} busy={busy||walking}
      send={(action,quote)=>void command(action,undefined,undefined,quote)} close={()=>setFloorPanel176(undefined)}
      regular={floorPanel176==="elder"?()=>{setFloorPanel176(undefined);openResident("elder",false);}:floorPanel176==="credit"?()=>{setFloorPanel176(undefined);setFloorPanel174("forge");}:undefined}
      station={id=>{setFloorPanel176(undefined);setFloorStation176(id);}}/>}
    {floorStation176&&state?.room==="herbalist_4"&&floor176?.enabled&&panel==="NONE"&&createPortal(<FloorStationBoundary172 key={floorStation176} onClose={()=>setFloorStation176(undefined)}>
      <Suspense fallback={<div className="modal-backdrop"><div className="oak-modal" role="dialog" aria-label="Сведения о лекарских рецептах"><p role="status">Открываем лекарскую книгу…</p><button type="button" className="iron-btn" onClick={()=>setFloorStation176(undefined)}>Закрыть</button></div></div>}>
       <FloorStation176 station={floorStation176} onWorked={()=>{setHerbalistEffect176(v=>v+1);void sync();}} onClose={()=>{setFloorStation176(undefined);void sync();}}/>
      </Suspense>
    </FloorStationBoundary172>,document.body)}
    {floorPanel174&&floor174?.enabled&&panel==="NONE"&&<SmelteryPanel174 mode={floorPanel174} data={floor174} busy={busy||walking}
      send={(action,quote)=>void command(action,undefined,undefined,quote)} close={()=>setFloorPanel174(undefined)}
      regular={floorPanel174==="elder"?()=>{setFloorPanel174(undefined);openResident("elder",false);}:undefined}
      station={id=>{setFloorPanel174(undefined);setFloorStation174(id);}}/>}
    {floorStation174&&state?.room==="smeltery_3"&&floor174?.enabled&&panel==="NONE"&&createPortal(<FloorStationBoundary172 key={floorStation174} onClose={()=>setFloorStation174(undefined)}>
      <Suspense fallback={<div className="modal-backdrop"><div className="oak-modal" role="dialog" aria-label="Сведения о кузнице"><p role="status">Открываем кузнечную книгу…</p><button type="button" className="iron-btn" onClick={()=>setFloorStation174(undefined)}>Закрыть</button></div></div>}>
       <FloorStation174 station={floorStation174} onWorked={()=>{setForgeEffect174(v=>v+1);void sync();}} onClose={()=>{setFloorStation174(undefined);void sync();}}/>
      </Suspense>
    </FloorStationBoundary172>,document.body)}
    {floorPanel172&&floor172?.enabled&&panel==="NONE"&&<ButcheryPanel172 mode={floorPanel172} data={floor172} busy={busy||walking}
      send={(action,quote)=>void command(action,undefined,undefined,quote)} close={()=>setFloorPanel172(undefined)}
      regular={floorPanel172==="elder"?()=>{setFloorPanel172(undefined);openResident("elder",false);}:undefined}/>}
    {floorStation172&&state?.room==="butchery_2"&&floor172?.enabled&&panel==="NONE"&&createPortal(<FloorStationBoundary172 key={floorStation172} onClose={()=>setFloorStation172(undefined)}>
      <Suspense fallback={<div className="modal-backdrop"><div className="oak-modal" role="dialog" aria-label="Сведения о мастерской"><p role="status">Открываем книгу припасов…</p><button type="button" className="iron-btn" onClick={()=>setFloorStation172(undefined)}>Закрыть</button></div></div>}>
       <FloorStation172 station={floorStation172} onClose={()=>{setFloorStation172(undefined);void sync();}}/>
      </Suspense>
    </FloorStationBoundary172>,document.body)}
    {resident&&<PortraitDialog key={resident.id} scene={resident.scene}
      portraitSrc={art+"portraits/"+resident124Art[resident.id].portrait+".png"}
      sending={busy} error={error} choose={id=>void command(id)} refresh={()=>void sync()}
      onDismiss={()=>{showResidentTalk(undefined);fail("");}} opener={residentOpener}
      context={<>{resident.id==="elder"&&<VoicePoint token={token} ids={["meet_borislav","first_workbench","first_expedition","gatekeeper_return"]} version={state?.revision}/>}<p className="resident124-task"><b>{resident.relation}</b>{resident.task&&<> · {resident.task}</>}</p>
        {residentQuip&&resident.scene.status==="completed"&&<p className="shron129-aside">«{residentQuip}»</p>}
        {resident.practice132?.map(topic=><details key={topic.id} data-resident-practice-132={topic.id}>
          <summary><img src={"/assets/043/"+topic.id+".webp"} alt="" width={28} height={28} decoding="async" loading="lazy"/><span>{topic.topic}<small>{topic.name}</small></span></summary>
          <p>{topic.text}</p>
        </details>)}</>}
      secondary={resident.id==="elder"&&state?.mire?{label:"Поговорить о старой гати",action:()=>{showResidentTalk(undefined);fail("");showMireTalk(true);}}:undefined}/>}
    {mireTalk && state?.mire && !returned && panel==="NONE" && <MireConversation
      mire={state.mire} current={state.chronicleBook?.chapter145?.current} voices={<><VoicePoint token={token} ids={["meet_borislav","first_workbench","first_expedition","gatekeeper_return"]} version={state.revision}/>
      {state.residents124?.some(r=>r.id==="elder")&&<button type="button" disabled={busy}
        onClick={()=>{showMireTalk(false);openResident("elder",false);}}>Личный разговор</button>}</>} busy={busy} send={command} close={()=>showMireTalk(false)}
      pack={()=>{showMireTalk(false);openWorldMap(world093Routes["Гнилая топь"]?.id)}}
      receipt={()=>{showMireTalk(false);showReturned(state.mire?.receipt)}}
      community={()=>{showMireTalk(false);store().setActiveModal("COMMUNITY")}}
      investigate={state.mireStory?.canOpen?enterMire:undefined} ridge={state.ridgeStory?.canOpen?enterRidge:undefined}/>}
    {showBuffyWindow245&&buffy245&&<Buffy245Window key={player.id} cat={buffy245} offer={buffyOffer245} close={()=>setBuffyOpen245(false)} start={startBuffy245} refreshStory={()=>{void sync();channel.current?.postMessage("sync");}}/>}
    {returned && !returned.custody286 && !state?.edge && <ExpeditionReturnModal summary={returned} quip={returned.revision===travelQuip?.revision?travelQuip.line:undefined}
      onClose={closeReturn163} onOpenBackpack={openReturnBackpack} postBattleAdvice={postBattlePanel161}/>}
    {bedOpen && panel==="NONE" && state?.room==="izba" && !state.edge &&
      <BedRestModal received251={sleepOrigin251.current.start} player={player} warm={Boolean(house.hearth?.seconds)} hearth={house.hearth} recovery={state.recover}
        busy={busy} result={bedRestResult} bedRest={state.bedRest} injuries261={state.injuries261} care261={state.injuryCare261} careWait261={state.injuryWait261} notice261={state.injuryNotice261} onCare261={id=>void command(id)} onClose={()=>showBed(false)} onRest={()=>void command("rest")} onNap={()=>void command("bed_nap")} onSleep={()=>void command("bed_sleep")} onCollect={()=>void command("bed_collect")}/>}
    {error && !resident && <div className="story-error">{error} <button onClick={()=>void sync()}>Сверить</button></div>}
    {player.status==="EXPEDITION" && player.onboarding_step===1 && <div className="story-error"><button onClick={()=>store().setActiveModal("MAP")}>Завершить начатую разведку</button></div>}
    {notesMount && state?.done && !state.edge && state.roads && createPortal(
      <div className="chronicle-journeys" role="group" aria-label="Путевые записи">
        <h3>Путевые записи</h3>
        <VoicePoint token={token} ids={["first_expedition"]} version={state.revision}/>
        <TravelNotes roads={state.roads} tracks={state.tracks} locked={busy||state.recover>0} send={command}/>
      </div>,notesMount)}
    {state?.edge ? (state.done?<Journey094 onJourneyMap={journeyRegion?()=>openWorldMap(journeyRegion,true):undefined} onValleyMap={coopEnabled&&fieldRegion?()=>openWorldMap(fieldRegion):undefined} viewerId={player.id} edge={state.edge} goal={localGoal} campaign={campaign} onCampaign={openCampaign} onGoal={()=>latestFollowGoal.current()} onRecords={()=>{requestRecords141(player.id);store().setActiveModal("CHRONICLE");}} conditions={conditions} quip={state.revision===travelQuip?.revision?travelQuip.line:undefined} send={command} busy={busy} revision={state.revision} maxHP={roadVitals.max_hp} maxEnergy={roadVitals.max_stamina}/>:<Forest edge={state.edge} send={command} busy={busy} guidance={firstSteps&&!guideOff}/>) : !state ? <p>Зажигаем лучину…</p> : journal && !state.done ?
      <section className="story-panel"><h2>{state.name}</h2>Доверие Борислава · {state.trust}<p>{state.receipt}</p>
        {Object.keys(state.items).filter(k=>state.items[k]>0).map(k=><p key={k}><Goods code={k} name={k}/> × {state.items[k]}</p>)}
        {state.journal.map((e,i)=><p key={i}>{e.title || e.label}</p>)}
        {state.voicesRead217?.map(note=><details key={note.id}><summary>{note.title}</summary><p>{note.choice}</p><p>{note.response}</p></details>)}
        <button onClick={()=>read(false)}>Вернуться</button></section>
    : kitView && firstSteps ? <TutorialKit702 view={kitView} items={state.items} crafted={state.craft224?.craftedItem}
        equipped={state.flags.includes("first_weapon_equipped")} mayEquip={state.action==="first_weapon_equipped"}
        busy={busy} onView={view=>{store().clearToast();setKitView(view);}}
        onEquip={()=>{setKitView(undefined);void command("first_weapon_equipped");}}
        onClose={()=>{store().clearToast();setKitView(undefined);}}/>
    : state.done&&sleeping251 ? <ActionRail702 as="footer" className="home bed-home251" aria-label="Герой спит">
      <RailEntry702 className="map nav217-entry" type="button" onClick={()=>showBed(true)} icon={<img src="/assets/052/bed.png" alt=""/>}>Лежанка</RailEntry702>
      <RailEntry702 className="bag nav217-entry" type="button" onPointerDown={warmBag148} onClick={()=>openEquipment093()} icon={<NavigationArt217 name="backpack" fallback={<img src="/assets/041/bag.webp" alt=""/>}/>}>Снаряжение</RailEntry702>
      <RailEntry702 className="book nav217-entry" type="button" onClick={()=>store().setActiveModal("CHRONICLE")} icon={<NavigationArt217 name="chronicle" fallback={<img src="/assets/041/book.webp" alt=""/>}/>}>Летопись</RailEntry702>
    </ActionRail702> : state.done ? <ActionRail702 as="footer" className="home" aria-label="Игровая навигация">{state.room==="sanctum_5"&&<button type="button" className="floor172-footer-up" disabled={busy||walking} onClick={()=>void command("up5")}>В чулан</button>}{state.room==="herbalist_4"&&<button type="button" className="floor172-footer-up" disabled={busy||walking} onClick={()=>void command("up4")}>В плавильню</button>}{state.room==="smeltery_3"&&<button type="button" className="floor172-footer-up" disabled={busy||walking} onClick={()=>void command("up3")}>В погреб</button>}{state.room==="butchery_2"&&<button type="button" className="floor172-footer-up" disabled={busy||walking} onClick={()=>void command("up2")}>В клеть</button>}{state.room==="izba" && <RailEntry702 className="map nav217-entry" onClick={()=>openWorldMap()} icon={<NavigationArt217 name="map" fallback={<img src="/assets/041/map.webp" alt=""/>}/>}>{spirit153?"К очагу":"Вылазка"}</RailEntry702>}<RailEntry702 className="bag nav217-entry" onPointerDown={warmBag148} onFocus={warmBag148} onClick={()=>store().setActiveModal("BAG")} icon={<NavigationArt217 name="backpack" fallback={<img src="/assets/041/bag.webp" alt=""/>}/>}>Сумка</RailEntry702>
      <RailEntry702 className="hut nav217-entry" data-needs170-active={house.needs170?.active||undefined} aria-label={house.needs170?.active?"Община: нужна помощь":house.phase==="DAY"&&house.night226?.morning?"Община: утренняя сводка":"Община"} onClick={()=>store().setActiveModal("COMMUNITY")} icon={<NavigationArt217 name="community" fallback={<img src="/assets/041/hut.webp" alt=""/>}/>}>Община</RailEntry702>
      {player.onboarding_step>0 && player.onboarding_step<5 && <button className="hatch" onClick={()=>{if(player.onboarding_step===2)void store().unlockHatch();else store().setActiveModal(player.onboarding_step===1?"MAP":player.onboarding_step===3?"WORKBENCH":"CHEST")}}>Продолжить</button>}
      <RailEntry702 className="book nav217-entry" onClick={()=>store().setActiveModal("CHRONICLE")} icon={<NavigationArt217 name="chronicle" fallback={<img src="/assets/041/book.webp" alt=""/>}/>}>Летопись</RailEntry702></ActionRail702>
    : talk ? <NpcDialogue681 key={state.revision} talk={talk} dialogueId={state.dialogueId142} firstSteps={firstSteps} firstEvening={state.firstEvening224} busy={busy} sceneEvent={state.stage===8} choose={id=>void command(id)}>
        {state.dialogueId142==="node_stove_briefing"&&<VoicePoint token={token} ids={["meet_borislav"]} version={state.revision} inline/>}
      </NpcDialogue681>
    : <footer>
        {firstSteps&&<div className="first142-inset">
          {opening&&!guideOff&&<p data-first142-quip>«Тепло само не придёт. Я пробовал ждать.»</p>}
          {!opening&&state.flags.includes("tinder_collected")&&
            <button type="button" onClick={()=>{store().clearToast();setKitView("bag");}}>Рюкзак</button>}
          {state.action==="first_weapon_equipped"&&
            <button type="button" onClick={()=>{store().clearToast();setKitView("gear");}}>Снаряжение</button>}
          {firstRoad&&guideOff&&<button type="button" onClick={()=>openWorldMap("overgrown_edge")}>Карта</button>}
          <button type="button" aria-pressed={guideOff} aria-description="Подсказки и осмотры можно пропустить. Сюжетные решения сохраняются." onClick={toggleGuide}>{guideOff?"Вернуть подсказки":"Скрыть подсказки"}</button>
        </div>}
        <button className="primary" disabled={busy} onClick={interactStory}>{opening?"Подойти к печи":firstRoad&&!guideOff?"Открыть карту":concise?.label??state.label}</button>
      </footer>}
  </main>);
}

const areas=[["overgrown_edge","Заросшая опушка"],["rotting_marsh","Гнилая топь"],["burnt_graveyard","Горелый погост"],["ancient_sanctum","Древнее капище"]] as const;
function ExpeditionFold({title,preview,children,expanded=false}:{
 title:string;preview?:string;children:React.ReactNode;expanded?:boolean;
}){
 return <details className="expedition-fold" open={expanded||undefined}>
   <summary><span className="fold-label"><strong>{title}</strong>{preview&&<small>{preview}</small>}</span><span className="fold-chevron" aria-hidden="true"/></summary>
   <div className="fold-content">{children}</div>
 </details>
}
function TravelFold({title,preview,children}:{title:string;preview?:string;children:React.ReactNode}){
 return <details className="chronicle-entry">
   <summary><span><strong>{title}</strong>{preview&&<small>{preview}</small>}</span><i aria-hidden="true"/></summary>
   <div className="fold-content">{children}</div>
 </details>;
}
function FateRows097({rows,label}:{rows:string[];label:string}){
 const [limit,extend]=useState(4);
 return <><ul className="expedition-story-list" aria-label={label}>{rows.slice(0,limit).map((text,index)=><li key={index}>{text}</li>)}</ul>
  {limit<rows.length&&<GameButton onClick={()=>extend(n=>n+4)}>Ещё записей: {rows.length-limit}</GameButton>}</>;
}
function TravelNotes({roads,tracks,locked,send}:{roads:Roads;tracks?:string[];locked:boolean;send:(action:string)=>void}){
 const hints=roads.hints.length;
 const hintsWord=hints%100>=11&&hints%100<=14?"следов":hints%10===1?"след":hints%10>=2&&hints%10<=4?"следа":"следов";
 return <>
   {!(roads.last||roads.hints.length||roads.finished.length||tracks?.length||roads.home.length)&&<p className="chronicle-empty">Нити появятся по ходу путешествий.</p>}
   {roads.last && <TravelFold key={roads.last} title="Последняя запись" preview={roads.last.split(" · ")[0]}>
     <p>{roads.last}</p>
   </TravelFold>}
   {!!(roads.hints.length+roads.finished.length) && <TravelFold title="Нити судьбы" preview={roads.finished.length+"/12 · "+hints+" "+hintsWord}>
     {!!roads.hints.length&&<FateRows097 label="Следы" rows={roads.hints}/>}
     {!!roads.finished.length&&<small>Завершённые нити перенесены в раздел «Итоги».</small>}
   </TravelFold>}
   {!!tracks?.length && <TravelFold title="Сюжетные следы" preview={"Записей: "+tracks.length}>
     <FateRows097 label="Сюжетные следы" rows={tracks}/>
   </TravelFold>}
   {roads.home.map(tale=><TravelFold key={tale.title} title={tale.title} preview="История у очага">
     <p>{tale.text}</p>{tale.choices.map(c=><GameButton key={c.id} disabled={locked} onClick={()=>send(c.id)}>{c.label}</GameButton>)}
   </TravelFold>)}
 </>;
}
function Forest({edge:e,send,busy,guidance}:{edge:Edge;send:(a:string)=>void;busy:boolean;guidance?:boolean}){
 const art=mireEncounterArt(e.event?.id);
 const currentMark=e.event?.id==="boundary_stone_carvings"?"/assets/102-private/map/04_stone_boundary.webp":e.event?.id==="overturned_cart_shishiga"?"/assets/shron217-private/props/broken_cart.webp":undefined;
 const haulCount=Object.values(e.bag).reduce((n,row)=>n+row.qty,0)+Number(!!e.key);
 const places=["starosta_cart","fallen_birch","abandoned_well","boundary_stone","return_trail"];
 const labels=["Телега старосты","Упавшая берёза","Колодец","Межевой камень","Обратная тропа"];
 function btn(id:string,label:string,cost=0,risk="",supplies:Record<string,number>={}, unavailable="",scenario=false){
   const missing=Object.entries(supplies).some(([k,n])=>(e.stock?.[k]||0)<n);
   const fixedShortFee=scenario&&!e.road&&e.event?.id?.startsWith("PROP_042_EVT_")&&cost>0;
   const reason=unavailable||(cost>e.energy?"Не хватает сил":missing?"Нет припасов":"");
   const battleMark=e.enemy>0?(id==="strike"?"blade":id==="retreat"?"back":id==="home"||id==="mire:return"?"home":undefined):undefined;
   return <Action681 key={id} className={"journey-choice"+(battleMark?" skirmish098-action":"")} data-early-action={id} icon={<ArtTrailIcon name={battleMark??travelVerb(id,label)}/>} data-journey-action={(id.startsWith("path:")||id==="mire:approach")?"path":(id==="home"||id==="mire:return")?"home":id==="retreat"?"retreat":id==="strike"?"strike":undefined}
     disabled={busy||!!reason} onClick={()=>send(id)}><span>{label}{battleMark&&cost>0?" · "+cost+" сил":!scenario&&cost>0?" · "+cost:""}</span>
     {fixedShortFee&&<small className="forest-choice-cost230" aria-label={cost+" сил"}><EnergyIcon220 size={15}/> {cost}</small>}
     {!scenario&&!e.road && Object.entries(supplies).map(([k,n])=><small key={k}>{k==="bast"?"Лыко":"Сухой сук"} ×{n}</small>)}
     {reason && <small>{scenario?"Недоступно":reason}</small>}</Action681>
 }
 const gearFold=<ExpeditionFold title="Снаряжение и припасы" preview={`Снаряжение: ${e.gear?.length??0} · Расходники: ${e.supplies?.length??0}`}>
       {e.gear?.map((i,n)=><p key={n}>{i.name} <Gauge value={i.now} max={i.maximum} type="wear"/></p>)}
       {e.gear?.some(i=>i.now<i.maximum) && btn("mend","Подлатать · железная полоса",0,"",{iron_strip:1})}
       {e.supplies?.map(i=>btn("use:"+i.id,i.name))}
       {!e.gear?.length&&!e.supplies?.length&&<p>Снаряжения и расходников нет.</p>}
     </ExpeditionFold>;
 return <Frame681 tone="leather" as="section" className={"story-panel forest expedition-panel early702-forest"+(e.road||e.area?" journey-scene":"")} data-early702-forest={e.enemy>0?"battle":e.event?"event":"path"} data-route-scene={e.scene} data-skirmish098={e.enemy>0?"legacy":undefined} key={e.event?.title||e.visited.length}>
   {(e.road||e.area)&&<div className={"journey-landscape"+(art?" mire-pile":"")} aria-hidden="true">
     {art&&<img src={art} width={768} height={1024} alt=""/>}
   </div>}
   <div className="early702-forest-scroll" role="region" aria-label="Событие и действия" tabIndex={0}>
   {e.road && !e.mire && <div className="road-hud">
     <div className="route-heading"><strong>{e.title}</strong><span>{e.mire?"Старая гать":`${e.solved||0} из ${e.limit}`}</span></div>
     {!e.mire&&!!e.limit&&<progress className="trip-progress" aria-label="Пройдено решений" max={e.limit} value={e.solved||0}/>}
     <small>Здоровье {e.hp} · Силы {e.energy}</small>
     <small>Ран {e.wounds}{e.bleed?" · Кровотечение":""}{e.curse?" · Проклятие на "+e.curse+" шага":""}</small>
     {gearFold}
   </div>}
   {e.sick && <small>Отравление · +1 к расходу сил</small>}
   {e.decisionResult163?<div className="edge-result230" role="status" aria-label="Последнее завершённое действие"><DecisionResult163 result={e.decisionResult163} compact702 hideRepeatedTitle702={e.event?.title===e.decisionResult163.title}/></div>:e.notice && <div className="road-notice" role="status">
    {e.visited.length>0&&!e.event&&!e.enemy&&<small className="road218-result-label">Последнее действие</small>}
    <JourneyReading153 key={e.notice} result title="Итог события" text={e.notice} compact702/>
   </div>}
   {e.enemy>0?<><Skirmish098 name={e.enemyName} hp={e.enemy}/>
     {guidance&&<p className="first142-hint">Удар тратит 2 силы. Если Шишига устоит, она ударит в ответ. Можно отступить.</p>}
     {btn("strike","Ударить",e.strikeCost??2)}</>:e.event?<>{e.chapter && <small>{e.chapter}</small>}<div className="early702-event-heading">{currentMark&&<img src={currentMark} alt="" decoding="async" onError={ev=>{ev.currentTarget.hidden=true;}}/>}<Plate681><h2>{e.event.title}</h2></Plate681></div>
     <JourneyReading153 key={e.event.id} title={e.event.title||"Событие в пути"} text={e.event.description} sign={e.event.sign} compact702/>
     {e.event.clueId&&<div className="mire-clue mire-clue-preview"><MireClueIcon id={e.event.clueId}/>Ремень на свае</div>}
     <div className="trail-choices">{e.event.choices.map(c=>btn(c.id,c.label,c.stamina_cost,"",c.supplies,c.unavailable,true))}</div></>:
     e.road ? <>
       {e.mire==="return"?<h2>{mireOutcomes[e.mireOutcome||""]||"Путь домой"}</h2>:e.complete?<p>Маршрут пройден. Отнеси добычу домой.</p>:e.paths?.length?
         e.paths.map(p=>btn(p.id,"Идти · "+p.name,e.step)):<p>Дальше прохода нет. Возвращайся с добычей.</p>}
       {e.camp && !e.complete && btn("camp","Привал · сухой сук",0,"",{dry_branch:1})}
     </> : e.area ? <>{e.exhausted?<p>Мест больше нет. Пора вернуться в избу с находками.</p>:btn("explore","Идти по следу",3)}</>
     : e.exhausted?<p className="edge-complete230" data-journey220-complete>{e.visited.length>=places.length?"Все места осмотрены.":"Сил на дальнейший путь не осталось."} Возвращайся с находками в избу.</p>
     : <div className="trails" role="group" aria-label="Осмотреть места">{places.map((p,i)=><Action681 key={p} data-early-action={p} icon={<ArtTrailIcon name={p==="return_trail"?"road":"eye"}/>} disabled={busy||e.visited.includes(p)||e.energy<3} onClick={()=>send(p)}>
       <span className="forest-choice-label230">{labels[i]}</span><span className="forest-choice-cost230">{e.visited.includes(p)?"Осмотрено ✓":e.energy<3?"Мало сил":<><EnergyIcon220 size={15}/>&nbsp;3</>}</span></Action681>)}</div>}
   {e.mire && <div className="mire-gear">{gearFold}</div>}
   {!e.mire && (e.event || (e.road && e.enemy>0)) && btn("retreat","Отступить")}
   {haulCount>0&&<details className="edge-haul230" key={e.decisionResult163?.id??`haul:${e.visited.length}`}>
     <summary aria-label={`Все находки в дороге: ${haulCount}${e.key?", ключ при тебе":""}`}><TravelIcon name="bag"/><span>Находки в дороге{e.key&&<small> · ключ</small>}</span><b>{haulCount}</b><i aria-hidden="true"/></summary>
     <div className="loot">{e.key && <span><Goods code="starosta_key" name="Ключ старосты ·"/> 1</span>}
       {Object.entries(e.bag).map(([key,b])=><span key={key}><Goods code={key} name={b.name}/> ×{b.qty}</span>)}</div>
   </details>}
   </div>
   <div className="early702-exit">{e.event&&e.event.choices.length>1&&<span className="early702-scroll-hint" aria-label="Список решений прокручивается"><b aria-hidden="true">↕</b><small>Решений: {e.event.choices.length}</small></span>}{btn(e.mire?"mire:return":"home","Вернуться в избу")}</div>
 </Frame681>
}
