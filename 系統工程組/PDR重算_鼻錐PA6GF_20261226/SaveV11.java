import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.*;
import info.openrocket.core.document.*;
import info.openrocket.core.logging.*;
import info.openrocket.core.material.Material;
import info.openrocket.core.rocketcomponent.*;
import java.io.*; import java.util.*;
// 撰寫：◆CC 2026-12-26。由 V10 另存 V11：鼻錐改自印 PA6-GF（密度 1.14 g/cm³，錐身壁厚 4 mm、肩部 4.5 mm），配重 0.30 改 0.60 kg，位置不變。不覆寫 V10。
public class SaveV11 { public static void main(String[] a) throws Exception { OpenRocketCore.initialize(); File in=new File(a[0]),out=new File(a[1]); if(out.exists()) throw new RuntimeException("exists");
  OpenRocketDocument doc=new GeneralRocketLoader(in).load(); NoseCone n=null; MassComponent b=null;
  for(RocketComponent c:doc.getRocket()){ if(c instanceof NoseCone)n=(NoseCone)c; if(c instanceof MassComponent&&c.getName().startsWith("鼻錐配重"))b=(MassComponent)c; }
  n.setMassOverridden(false); n.setAftShoulderThickness(.0045); n.setMaterial(Material.newMaterial(Material.Type.BULK,"PA6-GF",1140,true));
  double m=n.getComponentMass(); n.setMassOverridden(true); n.setOverrideMass(Math.round(m*1000)/1000.0);
  n.setName("頭錐v7 外形 自印 PA6-GF 錐身 4 mm、肩部 4.5 mm 423g（實心 CAD，EST）"); b.setName("鼻錐配重 600g（重心離鼻尖 100 mm）"); b.setComponentMass(.60);
  new GeneralRocketSaver().save(out,doc,new StorageOptions(),p->{}); System.out.println("shell "+m+" saved "+out.length()); System.exit(0); } }
