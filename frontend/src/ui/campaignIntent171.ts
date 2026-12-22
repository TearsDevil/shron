let viewer: string|undefined;
export function requestCampaign171(id:string){viewer=id;}
export function takeCampaign171(id?:string){
 const requested=!!id&&viewer===id;
 viewer=undefined;
 return requested;
}
