// Only exact material identities; decorative story props are not inventory.
export const giftNames243 = {
 story_marineris_spool:"Веретено с седой прядью",
 story_marineris_thread:"Вощёная нить",
 story_marineris_fur:"Заячий пух",
 story_marineris_flower:"Белый цветок",
 story_marineris_brooch:"Бронзовая лошадка",
 story_marineris_saltgift:"Морская соль",
};
export function giftIcon243(code:string):string|null{
 return Object.hasOwn(giftNames243,code)?"/assets/items243-private/"+code+".webp":null;
}
// Client path allowlist; disclosure remains exclusively in server-projected
// chronicle motifs, not a client inventory or a catalogue of future scenes.
const motifs243=new Set([
 "aksinya_bone_comb","buran_small_mitten","erofey_mittens","avdotya_voice_shard",
 "oles_double_spoon","devil_birch_contract","devil_copper_seal","silver_hidden_pot",
 "kuzma_copper_glasses","sacred_light_splinter","devil_broken_seal_r2","devil_mute_bell",
 "ustinya_bread","wooden_bell_tongue","caraway_crust","ustinya_letter","ustinya_ribbon",
 "bed_measuring_cord","grave_comb","silver_coat_clasp","watchman_buckle","bread_key",
 "semyon_spoon","iron_bell_tongue",
].map(stem=>"/assets/items243-private/motif_"+stem+".webp"));
export function storyMotif243(path:string):boolean{return motifs243.has(path)}
