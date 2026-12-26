import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.GeneralRocketLoader;
import info.openrocket.core.document.*;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import java.io.*; import java.util.*;
// 撰寫：◆CC 2026-12-25。V10 無風、朝正東、84°、阻力傘 1.10 m（只改記憶體），輸出 CG、CP、穩定度時序。
// 用法：java -Dfile.encoding=UTF-8 -cp "<openrocket-mcp-support 的 lib>/*" 本檔 <ork> <out.csv> <events.csv>
public class CgCp10 {
  public static void main(String[] a) throws Exception {
    OpenRocketCore.initialize();
    OpenRocketDocument doc = new GeneralRocketLoader(new File(a[0])).load();
    RecoveryDevice drogue=null;
    for (RocketComponent c : doc.getRocket()) if (c instanceof RecoveryDevice && c.getName().startsWith("阻力傘")) drogue=(RecoveryDevice)c;
    ((Parachute)drogue).setDiameter(1.10);
    Simulation s = doc.getSimulation(0).copy(); SimulationOptions o=s.getOptions();
    o.setLaunchIntoWind(false); o.setLaunchRodDirection(Math.PI/2);
    o.setWindSpeedAverage(0); o.setWindSpeedDeviation(0); o.setWindTurbulenceIntensity(0.1); o.setWindDirection(Math.PI/2);
    s.simulate(); FlightDataBranch b=s.getSimulatedData().getBranch(0);
    FlightDataType[] t={FlightDataType.TYPE_TIME,FlightDataType.TYPE_ALTITUDE,FlightDataType.TYPE_VELOCITY_TOTAL,FlightDataType.TYPE_MACH_NUMBER,FlightDataType.TYPE_MASS,FlightDataType.TYPE_CG_LOCATION,FlightDataType.TYPE_CP_LOCATION,FlightDataType.TYPE_STABILITY,FlightDataType.TYPE_AOA};
    PrintWriter w=new PrintWriter(a[1],"UTF-8"); w.println("time_from_ignition_s,altitude_m,speed_mps,mach,mass_kg,cg_mm,cp_mm,stability_cal,aoa_deg");
    int n=b.get(t[0]).size();
    for(int i=0;i<n;i++){ StringBuilder q=new StringBuilder(); for(int k=0;k<t.length;k++){ double v=b.get(t[k]).get(i); if(k==5||k==6)v*=1000; if(k==8)v=Math.toDegrees(v); q.append(k>0?",":"").append(String.format(Locale.ROOT,"%.5f",v)); } w.println(q);} w.close();
    PrintWriter e=new PrintWriter(a[2],"UTF-8"); e.println("time_from_ignition_s,event,source");
    for(FlightEvent ev:b.getEvents()) e.println(String.format(Locale.ROOT,"%.4f,%s,%s",ev.getTime(),ev.getType().name(),ev.getSource()==null?"":ev.getSource().getName().replace(","," "))); e.close();
    System.exit(0);
  }
}
