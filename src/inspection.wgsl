fn invisible(sec:u32,m:u32,sliced:bool)->bool{
 if(sec==18u){return !(m>=33u&&m<=36u)&&m!=18u&&m!=23u&&m!=24u&&m!=25u;}

 if(sec==9u){return sliced;}
 let shell=m==0u||m==26u||m==31u||m==32u||m>=37u;
 let frame=(m>=33u&&m<=36u)||m==18u||m==23u||m==24u||m==25u;
 let copper=m==13u;
 let motor=m==8u||m==9u||m==27u;
 let moving=m==6u||m==7u||m==12u||copper;
 // Basket window. Open the near frame only, leaving the soft parts in place.
 if(sec==20u){return shell||(frame&&sliced);}
 // Front service view, cone and dust cap lifted away.
 if(sec==21u){return !(moving||frame||motor);}
 // Section through the whole free driver, including cone and suspension.
 if(sec==22u){return shell||sliced;}
 // View from the magnet side, motor removed from visibility.
 if(sec==23u){return shell||motor;}
 // Magnetic circuit cut with the winding and fabric left intact.
 if(sec==24u){return !(moving||motor)||(motor&&sliced);}
 if(sec>=25u&&sec<=30u){return !shell;}
 if(sec==31u){return !motor;}
 if(sec==32u){return !(frame||moving);}
 
 // Inspection isolates the real moving triangles. Hidden parts keep colliding.
 if(sec==11u){return m!=6u&&m!=13u;}
 if(sec==12u){return m!=6u;}
 if(sec==13u){return m!=12u&&m!=6u;}
 if(sec==14u){return m!=13u&&m!=6u&&m!=23u&&m!=24u&&m!=25u;}
 if(sec==15u){return m<42u&&m!=37u&&m!=38u&&m!=31u&&m!=0u&&m!=26u&&m!=28u&&m!=29u;}
 if(sec==16u){return m!=8u&&m!=9u&&m!=27u&&m!=6u&&m!=13u||sliced;}
 if(sec==10u){return m==0u||m==26u||m==31u||m==37u||m==38u||m==42u||m==44u||m==45u;}
 if(sec==17u){return m>=37u||m==31u||m==0u||m==26u;}
 return false;
}

