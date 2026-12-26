import {currentRequest223,requestStamp223} from "../store/snapshot223";
import {useGameStore} from "../store/useGameStore";
import type {SparksState153} from "./model";

export function publishSparks153(state?:SparksState153,source?:object){
  if(!state)return;
  const {snapshot,token}=useGameStore.getState();
  if(!snapshot||source&&!currentRequest223(requestStamp223(source),token))return;
  const previous=snapshot.me.sparks153;
  if(previous&&((previous.commandRev??0)>(state.commandRev??0)||previous.now>state.now))return;
  const {now:_,...current}=state;
  if(previous){
    const {now:_previous,...old}=previous;
    if(JSON.stringify(old)===JSON.stringify(current))return;
  }
  useGameStore.setState({snapshot:{...snapshot,me:{...snapshot.me,sparks153:state}}});
}
