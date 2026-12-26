import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.GeneralRocketLoader;
import info.openrocket.core.document.*;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import java.io.*; import java.util.*;
// 撰寫：◆CC 2026-12-26。V11 各鼻錐重量、配重、航電重量下的重心與最低穩定度；無風、84°。只改記憶體。
// 用法：java -cp "<lib>/*" AvLimit.java <V11.ork> <out.csv> <鼻錐kg,配重kg,航電kg> …
public class AvLimit { public static void main(String[] a) throws Exception { OpenRocketCore.initialize(); OpenRocketDocument doc=new GeneralRocketLoader(new File(a[0])).load(); NoseCone n=null; MassComponent b=null,av=null;
  for(RocketComponent c:doc.getRocket()){ if(c instanceof NoseCone)n=(NoseCone)c; if(c instanceof MassComponent){ if(c.getName().startsWith("鼻錐配重"))b=(MassComponent)c; if(c.getName().startsWith("航電"))av=(MassComponent)c; } }
  PrintWriter w=new PrintWriter(a[1],"UTF-8"); w.println("nose_kg,ballast_kg,avionics_kg,liftoff_kg,cg_mm,rail_cal,min_below_M0.3_cal,max_cal,apogee_m");
  for(int k=2;k<a.length;k++){ String[] q=a[k].split(","); n.setOverrideMass(Double.parseDouble(q[0])); b.setComponentMass(Double.parseDouble(q[1])); av.setComponentMass(Double.parseDouble(q[2]));
    Simulation s=doc.getSimulation(0).copy(); SimulationOptions o=s.getOptions(); o.setLaunchIntoWind(false); o.setLaunchRodDirection(Math.PI/2); o.setWindSpeedAverage(0); o.setWindSpeedDeviation(0); o.setWindTurbulenceIntensity(.1); o.setWindDirection(Math.PI/2); s.simulate();
    FlightDataBranch f=s.getSimulatedData().getBranch(0); double rod=-1; for(FlightEvent e:f.getEvents()) if(e.getType()==FlightEvent.Type.LAUNCHROD&&rod<0) rod=e.getTime();
    List<Double> T=f.get(FlightDataType.TYPE_TIME),S=f.get(FlightDataType.TYPE_STABILITY),K=f.get(FlightDataType.TYPE_MACH_NUMBER); int r=0; double min=99,max=0;
    for(int i=0;i<T.size();i++){ if(T.get(i)<=rod+1e-9)r=i; double z=S.get(i); if(Double.isNaN(z)||T.get(i)<rod-1e-9)continue; if(T.get(i)<8&&K.get(i)<=.3&&z<min)min=z; if(T.get(i)<20&&z>max)max=z; }
    w.println(String.format(Locale.ROOT,"%s,%.3f,%.1f,%.3f,%.3f,%.3f,%.1f",a[k],f.get(FlightDataType.TYPE_MASS).get(0),f.get(FlightDataType.TYPE_CG_LOCATION).get(0)*1000,S.get(r),min,max,s.getSimulatedData().getMaxAltitude())); w.flush(); }
  w.close(); System.exit(0); } }
