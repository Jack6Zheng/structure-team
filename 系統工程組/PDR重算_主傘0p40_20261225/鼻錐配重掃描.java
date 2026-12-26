import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.GeneralRocketLoader;
import info.openrocket.core.document.*;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.rocketcomponent.position.AxialMethod;
import info.openrocket.core.simulation.*;
import java.io.*; import java.util.*;
// 撰寫：◆CC 2026-12-25。鼻錐配重掃描：主傘 2.32 m、0.40 kg，阻力傘 1.10 m、0.294 kg。模型只改記憶體。
// 用法：java -cp "<lib>/*" Ballast <ork> <out.csv>
public class Ballast {
  static OpenRocketDocument doc;
  static String run(String name) throws Exception {
    Simulation s=doc.getSimulation(0).copy(); SimulationOptions o=s.getOptions(); o.setLaunchIntoWind(false); o.setLaunchRodDirection(Math.PI/2);
    o.setWindSpeedAverage(0); o.setWindSpeedDeviation(0); o.setWindTurbulenceIntensity(.1); o.setWindDirection(Math.PI/2); s.simulate();
    FlightData d=s.getSimulatedData(); FlightDataBranch b=d.getBranch(0); double rod=-1; for(FlightEvent e:b.getEvents()) if(e.getType()==FlightEvent.Type.LAUNCHROD&&rod<0) rod=e.getTime();
    List<Double> T=b.get(FlightDataType.TYPE_TIME),S=b.get(FlightDataType.TYPE_STABILITY),K=b.get(FlightDataType.TYPE_MACH_NUMBER); int r=0; double min=99,tm=0,max=0;
    for(int i=0;i<T.size();i++){ if(T.get(i)<=rod+1e-9)r=i; double q=S.get(i); if(Double.isNaN(q)||T.get(i)<rod-1e-9)continue; if(T.get(i)<8&&K.get(i)<=.3&&q<min){min=q;tm=T.get(i);} if(T.get(i)<20&&q>max)max=q; }
    return String.format(Locale.ROOT,"%s,%.3f,%.1f,%.3f,%.3f,%.3f,%.2f,%.1f",name,b.get(FlightDataType.TYPE_MASS).get(0),b.get(FlightDataType.TYPE_CG_LOCATION).get(0)*1000,S.get(r),min,max,d.getLaunchRodVelocity(),d.getMaxAltitude());
  }
  public static void main(String[] a) throws Exception {
    OpenRocketCore.initialize(); doc=new GeneralRocketLoader(new File(a[0])).load(); NoseCone nose=null; Parachute dr=null,mn=null;
    PrintWriter w=new PrintWriter(a[1],"UTF-8");
    for(RocketComponent c:doc.getRocket()){ if(c instanceof NoseCone)nose=(NoseCone)c; if(c instanceof Parachute){ if(c.getName().startsWith("阻力傘"))dr=(Parachute)c; else if(c.getName().startsWith("主"))mn=(Parachute)c; }
      System.out.println(String.format(Locale.ROOT,"COMP %s | %s | %.4f kg | x=%.1f mm L=%.1f",c.getClass().getSimpleName(),c.getName(),c.getMass(),c.toAbsolute(info.openrocket.core.util.Coordinate.ZERO)[0].getX()*1000,c.getLength()*1000)); }
    dr.setDiameter(1.10); dr.setMassOverridden(true); dr.setOverrideMass(.294); mn.setDiameter(2.32); mn.setMassOverridden(true); mn.setOverrideMass(.40); nose.setMassOverridden(true);
    MassComponent b=new MassComponent(); b.setName("鼻錐配重"); b.setLength(.02); b.setRadius(.02); b.setComponentMass(0); nose.addChild(b); b.setAxialMethod(AxialMethod.TOP);
    w.println("case,liftoff_kg,cg_mm,rail_cal,min_below_M0.3_cal,max_cal,rail_v,apogee_m");
    for(double x:new double[]{.09,.20}) for(double n:new double[]{.7,.508}) for(double q:new double[]{0,.05,.1,.15,.2,.25,.3,.35,.4,.5,.6}){ b.setAxialOffset(x); nose.setOverrideMass(n); b.setComponentMass(q); w.println(run(String.format(Locale.ROOT,"x%.0f_nose%.3f_bal%.2f",x*1000+10,n,q))); }
    w.close(); System.exit(0);
  }
}
