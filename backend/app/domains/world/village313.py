"""Authored local trial and witness record.
Native stockade is authoritative for custody, price, death and returned items.
Local 073–084 recollection never runs an additional prison engine.
"""
LOCAL={
 "DV-067.R309-01":(2,None,""),"DV-068.R309-02":(2,None,""),
 "DV-070.R309-02":(3,None,""),"DV-070.R309-03":(5,None,""),
 "DV-072.R309-04":(4,None,""),"DV-075.R309-03":(2,None,""),
 "DV-077.R309-01":(4,None,""),"DV-077.R309-02":(3,None,""),
 "DV-081.R309-01":(4,None,""),"DV-082.R309-03":(5,None,""),
 "DV-083.R309-02":(3,"smith",""),"DV-083.R309-03":(4,None,"")
}
# These are local facts, not global crimes, money or player inventory.
REL={
 "DV-064.R309-03":("trial","work_alibi"),
 "DV-065.R309-01":("darya","testified"),"DV-065.R309-02":("painter","testified"),
 "DV-065.R309-03":("agafya","testified"),"DV-065.R309-04":("rescued_guest","testified"),
 "DV-066.R309-01":("trial","cleared"),"DV-066.R309-03":("trial","cleared"),
 "DV-067.R309-01":("trial","forged_lot_observed"),"DV-067.R309-02":("trial","forged_lot_observed"),
 "DV-068.R309-02":("savely","deposed"),"DV-078.R309-01":("warden_son","asked_consent"),
 "DV-078.R309-02":("warden","agreed"),"DV-079.R309-02":("warden_son","helped"),
 "DV-082.R309-01":("warden_son","reunited"),"DV-083.R309-01":("warden_son","reunited"),
 "DV-081.R309-01":("marfa","saved"),"DV-084.R309-02":("prisoners","guided")}
def record(state,action):
    if action in REL:
        npc,event=REL[action];state["relations"].setdefault(npc,[]).append(event)
    if action in {"DV-068.R309-01","DV-068.R309-05","DV-069.R309-04"}:
        state["obligations"]["trial_watch"]={"action":action,"status":"accepted"}
