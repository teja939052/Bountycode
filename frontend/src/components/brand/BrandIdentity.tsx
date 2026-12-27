import { Link } from "react-router-dom";
import "./BrandIdentity.css";

export function BrandIdentity({to="/",compact=false}:{to?:string;compact?:boolean}){
  return <Link to={to} className={"bci-brand"+(compact?" bci-compact":"")} aria-label="BountyCode home">
    <img src="/bountycode-knot.png" width={112} height={103} alt="" decoding="async"/>
    <span className="bci-word" aria-hidden="true"><b>Bo</b>unty<b>Co</b>de</span>
  </Link>;
}
