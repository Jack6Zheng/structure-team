import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.*;
import info.openrocket.core.document.*;
import info.openrocket.core.logging.*;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.rocketcomponent.position.AxialMethod;
import java.io.*; import java.util.*;
// 撰寫：◆CC 2026-12-25。由 V9 另存 V10：主傘 2.32 m、0.40 kg；阻力傘 1.10 m、0.294 kg；鼻錐配重 0.30 kg，重心離鼻尖 100 mm。不覆寫 V9。
public class SaveV10 { public static void main(String[] a) throws Exception { OpenRocketCore.initialize(); File in=new File(a[0]),out=new File(a[1]); if(out.exists()) throw new RuntimeException("exists");
  OpenRocketDocument doc=new GeneralRocketLoader(in).load(); NoseCone nose=null; Parachute dr=null,mn=null; for(RocketComponent c:doc.getRocket()){ if(c instanceof NoseCone)nose=(NoseCone)c; if(c instanceof Parachute){ if(c.getName().startsWith("阻力傘"))dr=(Parachute)c; else mn=(Parachute)c; } }
  dr.setDiameter(1.10); dr.setMassOverridden(true); dr.setOverrideMass(.294); dr.setName("阻力傘 1.10 m 294g（按面積換算 EST）"); mn.setDiameter(2.32); mn.setMassOverridden(true); mn.setOverrideMass(.40); mn.setName("主傘 2.32 m 400g（回收組規格書估計 EST）");
  MassComponent b=new MassComponent(); b.setName("鼻錐配重 300g（重心離鼻尖 100 mm）"); b.setLength(.02); b.setRadius(.02); b.setComponentMass(.30); nose.addChild(b); b.setAxialMethod(AxialMethod.TOP); b.setAxialOffset(.09);
  new GeneralRocketSaver().save(out,doc,new StorageOptions(),p->{}); System.out.println("saved "+out.length()); System.exit(0); } }
