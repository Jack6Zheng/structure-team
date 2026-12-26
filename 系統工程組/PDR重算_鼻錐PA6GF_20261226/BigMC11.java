import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.GeneralRocketLoader;
import info.openrocket.core.document.*;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import info.openrocket.core.models.wind.*;
import java.io.*; import java.nio.charset.StandardCharsets; import java.nio.file.*; import java.util.*;
// 撰寫：◆CC 2026-12-26。V11 重算版：主傘 2.32 m、0.40 kg，鼻錐 PA6-GF、配重 0.60 kg。模型只改記憶體。
// 最後加參數 light：最輕理想狀態，鼻錐 0.381、阻力傘 0.294、主傘 0.40、航電 1.5 kg，起飛 27.327 kg。不加就是 28.5 kg。
// 用法：java -Dfile.encoding=UTF-8 -cp "<openrocket-mcp-support 的 lib>/*" 本檔 <ork> <flat|layer> <可發射時段風廓線.csv> <編號清單.txt> - <out.csv> [light]
// 起飛總重固定 28.5 kg（隊長 2026-12-24）：航電、鼻錐、傘的重量仍隨機，差額補在全箭重心附近。
// 每組的亂數只由編號決定，分批跑或重跑結果相同。
public class BigMC11 {
  static final double[][] ZONE={{2036,-1895},{921,-1895},{-51,-136},{-51,142},{921,1840},{2036,1840},{2807,19}}; // 附件06 安全回收區域，相對發射點（東, 北）m
  static final double[] ALT={0,800,1500,3100,4000};
  static boolean inside(double e,double n){boolean c=false;for(int i=0,j=ZONE.length-1;i<ZONE.length;j=i++){double[] a=ZONE[i],b=ZONE[j];if((a[1]>n)!=(b[1]>n)&&e<(b[0]-a[0])*(n-a[1])/(b[1]-a[1])+a[0])c=!c;}return c;}
  static double edge(double e,double n){double m=1e9;for(int i=0,j=ZONE.length-1;i<ZONE.length;j=i++){double[] a=ZONE[i],b=ZONE[j];double dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((e-a[0])*dx+(n-a[1])*dy)/(dx*dx+dy*dy)));m=Math.min(m,Math.hypot(e-a[0]-t*dx,n-a[1]-t*dy));}return m;}
  static double u(Random r,double a,double b){return a+(b-a)*r.nextDouble();}
  static double g(Random r,double m,double s,double lim){double z=Math.max(-lim,Math.min(lim,r.nextGaussian()));return m+s*z;}
  public static void main(String[] a) throws Exception {
    OpenRocketCore.initialize(); OpenRocketDocument doc=new GeneralRocketLoader(new File(a[0])).load();
    MassComponent av=null; Parachute dr=null,mn=null; RocketComponent nose=null;
    for(RocketComponent c:doc.getRocket()){String n=c.getName(); if(c instanceof MassComponent&&n.startsWith("航電"))av=(MassComponent)c; if(c instanceof NoseCone)nose=c;
      if(c instanceof Parachute){ if(n.startsWith("阻力傘"))dr=(Parachute)c; else if(n.startsWith("主"))mn=(Parachute)c; } }
    BodyTube pt=null; for(RocketComponent c:doc.getRocket()) if(c instanceof BodyTube&&c.getName().startsWith("任務酬載"))pt=(BodyTube)c; MassComponent bal=new MassComponent(); bal.setName("補重至 28.5 kg"); bal.setLength(.02); bal.setRadius(.02); bal.setComponentMass(0); pt.addChild(bal); bal.setAxialMethod(info.openrocket.core.rocketcomponent.position.AxialMethod.TOP); bal.setAxialOffset(.92); dr.setDiameter(1.10); mn.setDiameter(2.32); List<String> L=Files.readAllLines(Paths.get(a[2]),StandardCharsets.UTF_8);
    boolean layer=a[1].equals("layer"),light=a.length>6&&a[6].equals("light"); List<String> ids=Files.readAllLines(Paths.get(a[3])); // 本版只跑編號清單 a[3]；a[4] 不用
    PrintWriter w=new PrintWriter(a[5],"UTF-8");
    w.println("id,wind_set,profile,s0_mps,d0_deg,s3100_mps,d3100_deg,cd_mult,rod_deg,az_deg,av_kg,nose_kg,drogue_kg,main_kg,drogue_cd,main_cd,drogue_delay_s,main_alt_m,liftoff_kg,rail_stab_cal,apogee_m,east_m,north_m,in_zone,edge_m,flight_s,ground_v_mps");
    int done=0; for(String q:ids){ int i=Integer.parseInt(q.trim()); Random r=new Random(20261224L*1000003L+i*7919L+(layer?1:0)); for(int k=0;k<5;k++)r.nextDouble();
      double cp=r.nextDouble(); int si=cp<.15?12:cp<.85?11:13; double cm=si==12?.9:si==11?1.0:1.1;
      double rod=g(r,6,.5,2),az=g(r,90,1,2),am=g(r,1.5,.25,2.5),nm=u(r,.381,.508),dm=u(r,.25,.35),mm=.40+0*r.nextDouble(),dc=u(r,.65,.80),mc=u(r,.65,.80),dl=u(r,.96,2.6),ma=g(r,300,10,2);
      double[] sp=new double[5],di=new double[5]; String pn="uniform0-4";
      if(layer){ String[] p=L.get(1+i%(L.size()-1)).split(","); pn=p[0]; double f=g(r,1,.1,2),t=g(r,0,10,2); for(int k=0;k<4;k++){sp[k]=Double.parseDouble(p[1+2*k])*f;di[k]=Double.parseDouble(p[2+2*k])+t;} sp[4]=sp[3];di[4]=di[3]; }
      else { double v=u(r,0,4),d=u(r,0,360); Arrays.fill(sp,v);Arrays.fill(di,d); }
      if(light){am=1.5;nm=.381;dm=.294;mm=.40;} av.setComponentMass(am); bal.setComponentMass(light?0:Math.max(0,28.5-(24.7520+am+nm+dm+mm))); nose.setMassOverridden(true); nose.setOverrideMass(nm); dr.setMassOverridden(true); dr.setOverrideMass(dm); mn.setMassOverridden(true); mn.setOverrideMass(mm); dr.setCD(dc); mn.setCD(mc);
      Simulation b0=doc.getSimulation(si); dr.getDeploymentConfigurations().get(b0.getFlightConfigurationId()).setDeployDelay(dl); mn.getDeploymentConfigurations().get(b0.getFlightConfigurationId()).setDeployAltitude(ma);
      try { Simulation s=b0.copy(); SimulationOptions o=s.getOptions(); o.setLaunchIntoWind(false); o.setLaunchRodAngle(Math.toRadians(rod)); o.setLaunchRodDirection(Math.toRadians(az)); o.setRandomSeed(r.nextInt());
        if(layer){ o.setWindModelType(WindModelType.MULTI_LEVEL); MultiLevelPinkNoiseWindModel m=o.getMultiLevelWindModel(); m.clearLevels(); for(int k=0;k<5;k++)m.addWindLevel(ALT[k],sp[k],Math.toRadians(di[k]),Double.valueOf(sp[k]*.1)); }
        else { o.setWindModelType(WindModelType.AVERAGE); o.setWindSpeedAverage(sp[0]); o.setWindSpeedDeviation(sp[0]*.1); o.setWindTurbulenceIntensity(.1); o.setWindDirection(Math.toRadians(di[0])); }
        s.simulate(); FlightData d=s.getSimulatedData(); FlightDataBranch b=d.getBranch(0); double la=o.getLaunchLatitude(),lo=o.getLaunchLongitude(),R=6371000,x=b.getLast(FlightDataType.TYPE_LATITUDE),y=b.getLast(FlightDataType.TYPE_LONGITUDE),n,e;
        if(Math.abs(x)<2*Math.PI){n=(x-Math.toRadians(la))*R;e=(y-Math.toRadians(lo))*R*Math.cos(Math.toRadians(la));}else{n=Math.toRadians(x-la)*R;e=Math.toRadians(y-lo)*R*Math.cos(Math.toRadians(la));}
        double tr=0; for(FlightEvent ev:b.getEvents())if(ev.getType()==FlightEvent.Type.LAUNCHROD){tr=ev.getTime();break;} double st=0; List<Double> T=b.get(FlightDataType.TYPE_TIME),S=b.get(FlightDataType.TYPE_STABILITY); for(int k=0;k<T.size()&&T.get(k)<=tr+1e-9;k++)st=S.get(k);
        boolean in=inside(e,n); w.println(String.format(Locale.ROOT,"%d,%s,%s,%.2f,%.0f,%.2f,%.0f,%.1f,%.2f,%.2f,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%.2f,%.0f,%.3f,%.3f,%.1f,%.1f,%.1f,%b,%.0f,%.1f,%.2f",i,a[1],pn,sp[0],di[0],sp[3],di[3],cm,90-rod,az,am,nm,dm,mm,dc,mc,dl,ma,b.get(FlightDataType.TYPE_MASS).get(0),st,d.getMaxAltitude(),e,n,in,(in?1:-1)*edge(e,n),b.getLast(FlightDataType.TYPE_TIME),d.getGroundHitVelocity()));
      } catch(Exception ex){ w.println(i+","+a[1]+",ERROR "+ex.toString().replace(',',' ').replace('\n',' ')); }
      if(++done%5==0)w.flush(); }
    w.close(); System.exit(0);
  }
}
