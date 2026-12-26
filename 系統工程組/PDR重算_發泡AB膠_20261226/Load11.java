import info.openrocket.core.startup.OpenRocketCore;
import info.openrocket.core.file.GeneralRocketLoader;
import info.openrocket.core.document.OpenRocketDocument;
import info.openrocket.core.document.Simulation;
import info.openrocket.core.rocketcomponent.*;
import info.openrocket.core.simulation.*;
import info.openrocket.core.models.wind.*;
import java.io.*;
import java.util.*;

/** 撰寫：◆CC 2026-12-26。V11 重算版。阻力傘 1.10 m、主傘 2.32 m 重跑（衝擊力、主傘備援計時器、落點）。.ork 只讀進記憶體，不存檔。用法：<ork> */
public class Load11 {
    static final double[][] ZONE = { // 附件06 安全回收區域 A..G（東 m, 北 m）
        {2036, -1895}, {921, -1895}, {-51, -136}, {-51, 142}, {921, 1840}, {2036, 1840}, {2807, 19}};
    static final double[] ALT = {0, 800, 1500, 3100, 4000};
    static final double[] CALM = {0, 0, 0, 0, 0}, CONST4 = {4, 4, 4, 4, 4}, DESIGN = {4, 6.9, 11.1, 13.1, 13.1};

    static OpenRocketDocument doc;
    static Simulation base;
    static MassComponent avionics;
    static Parachute drogue, main_;

    static class Run {
        FlightDataBranch br; double dep = -1, depMain = -1, apogee, tApogee, flight;
        double at(FlightDataType t, double time) {
            List<Double> ts = br.get(FlightDataType.TYPE_TIME), v = br.get(t);
            double r = v.get(0);
            for (int i = 0; i < ts.size() && ts.get(i) <= time + 1e-9; i++) r = v.get(i);
            return r;
        }
        /** Cx 法 kN（Cx 1.7、X1 1、Cd 0.72） */
        double load(double time, double area) {
            double va = airspeed(time);
            double rho = at(FlightDataType.TYPE_AIR_PRESSURE, time) / (287.05 * at(FlightDataType.TYPE_AIR_TEMPERATURE, time));
            return 1.7 * 0.5 * rho * va * va * 0.72 * area / 1000.0;
        }
        double airspeed(double time) {
            return at(FlightDataType.TYPE_MACH_NUMBER, time) * at(FlightDataType.TYPE_SPEED_OF_SOUND, time);
        }
        /** 過最高點後降到高度 h 的時間；沒降到回傳 NaN */
        double timeAt(double h) {
            List<Double> ts = br.get(FlightDataType.TYPE_TIME), z = br.get(FlightDataType.TYPE_ALTITUDE);
            for (int i = 1; i < ts.size(); i++)
                if (ts.get(i) > tApogee && z.get(i) <= h) return ts.get(i - 1) + (ts.get(i) - ts.get(i - 1)) * (z.get(i - 1) - h) / (z.get(i - 1) - z.get(i));
            return Double.NaN;
        }
    }

    /** mainEvent: null = .ork 原設定（300 m）；NEVER；LAUNCH + 秒數 */
    static Run sim(double[] wind, double fromDeg, int seedSim, double dm, double delay, double dia, double cd,
                   DeploymentConfiguration.DeployEvent mainEvent, double mainDelay) throws Exception {
        Simulation s = base.copy();
        SimulationOptions o = s.getOptions();
        o.setLaunchIntoWind(false);
        o.setLaunchRodDirection(Math.PI / 2);
        o.setRandomSeed(doc.getSimulation(seedSim).getOptions().getRandomSeed());
        o.setWindModelType(WindModelType.MULTI_LEVEL);
        MultiLevelPinkNoiseWindModel m = o.getMultiLevelWindModel();
        m.clearLevels();
        for (int i = 0; i < ALT.length; i++) m.addWindLevel(ALT[i], wind[i], Math.toRadians(fromDeg), Double.valueOf(wind[i] * 0.1));
        avionics.setComponentMass(1.5 + dm);
        drogue.setDiameter(dia);
        drogue.setCD(cd);
        drogue.getDeploymentConfigurations().get(base.getFlightConfigurationId()).setDeployDelay(delay);
        DeploymentConfiguration mc = main_.getDeploymentConfigurations().get(base.getFlightConfigurationId());
        DeploymentConfiguration.DeployEvent keepEvent = mc.getDeployEvent();
        double keepDelay = mc.getDeployDelay();
        if (mainEvent != null) { mc.setDeployEvent(mainEvent); mc.setDeployDelay(mainDelay); }
        s.simulate();
        mc.setDeployEvent(keepEvent);
        mc.setDeployDelay(keepDelay);
        Run r = new Run();
        FlightData d = s.getSimulatedData();
        r.br = d.getBranch(0);
        r.apogee = d.getMaxAltitude();
        r.tApogee = d.getTimeToApogee();
        r.flight = d.getFlightTime();
        for (FlightEvent ev : r.br.getEvents()) {
            if (ev.getType() != FlightEvent.Type.RECOVERY_DEVICE_DEPLOYMENT) continue;
            if (ev.getSource().getID().equals(drogue.getID())) r.dep = ev.getTime();
            if (ev.getSource().getID().equals(main_.getID())) r.depMain = ev.getTime();
        }
        return r;
    }

    static double[] eastNorth(Run r) {
        SimulationOptions o = base.getOptions();
        double R = 6371000.0, lat0 = o.getLaunchLatitude(), lon0 = o.getLaunchLongitude();
        double lat = r.br.getLast(FlightDataType.TYPE_LATITUDE), lon = r.br.getLast(FlightDataType.TYPE_LONGITUDE);
        if (Math.abs(lat) < 2 * Math.PI) { lat = Math.toDegrees(lat); lon = Math.toDegrees(lon); }
        return new double[] {Math.toRadians(lon - lon0) * R * Math.cos(Math.toRadians(lat0)), Math.toRadians(lat - lat0) * R};
    }

    static boolean inside(double e, double n) {
        boolean c = false;
        for (int i = 0, j = ZONE.length - 1; i < ZONE.length; j = i++) {
            double[] a = ZONE[i], b = ZONE[j];
            if ((a[1] > n) != (b[1] > n) && e < (b[0] - a[0]) * (n - a[1]) / (b[1] - a[1]) + a[0]) c = !c;
        }
        return c;
    }

    public static void main(String[] a) throws Exception {
        Locale.setDefault(Locale.ROOT);
        OpenRocketCore.initialize();
        doc = new GeneralRocketLoader(new File(a[0])).load();
        for (RocketComponent c : doc.getRocket()) {
            if (c instanceof MassComponent && c.getName().startsWith("航電")) avionics = (MassComponent) c;
            if (c instanceof Parachute && c.getName().startsWith("阻力傘")) drogue = (Parachute) c;
            if (c instanceof Parachute && c.getName().startsWith("主")) main_ = (Parachute) c;
        }
        base = doc.getSimulation(0);
        DeploymentConfiguration mc = main_.getDeploymentConfigurations().get(base.getFlightConfigurationId());
        System.out.printf("MODEL drogue D=%.3f Cd=%.3f | main D=%.3f Cd=%.3f event=%s alt=%.0f%n", drogue.getDiameter(), drogue.getCD(),
            main_.getDiameter(), main_.getCD(), mc.getDeployEvent(), mc.getDeployAltitude());
        double oldD = drogue.getDiameter(), NEW = 1.10;
        double aNew = Math.PI * NEW * NEW / 4, aMain = 4.227;
        int[] seeds = {4, 14, 15};
        DeploymentConfiguration.DeployEvent never = DeploymentConfiguration.DeployEvent.NEVER, launch = DeploymentConfiguration.DeployEvent.LAUNCH;

        // 1. 衝擊力（主傘 300 m）
        for (double[] w : new double[][] {CONST4, DESIGN})
            for (double dm : new double[] {0, 0.8348})
                for (double delay : new double[] {0.96, 2.0, 2.6}) {
                    double dr = 0, mn = 0, v300 = 0, v3000 = 0, vm = 0;
                    for (int sd : seeds) {
                        Run r = sim(w, 90, sd, dm, delay, NEW, 0.72, null, 0);
                        dr = Math.max(dr, r.load(r.dep, aNew));
                        mn = Math.max(mn, r.load(r.depMain, aMain));
                        vm = Math.max(vm, r.airspeed(r.depMain));
                        v3000 = -r.at(FlightDataType.TYPE_VELOCITY_Z, r.timeAt(2500));
                        v300 = -r.at(FlightDataType.TYPE_VELOCITY_Z, r.timeAt(350));
                    }
                    System.out.printf("LOAD top=%.1f dm=%.3f delay=%.2f drogue2x=%.2f main2x=%.2f mainAirspeed=%.1f descent2500=%.1f descent350=%.1f%n",
                        w[3], dm, delay, 2 * dr, 2 * mn, vm, v3000, v300);
                    System.out.flush();
                }

        for (double dm : new double[] {-0.8348, 0, 0.8348}) for (double cd : new double[] {0.65, 0.72, 0.80}) { Run r = sim(DESIGN, 90, 4, dm, 2.6, NEW, cd, null, 0); double q = r.load(r.depMain, aMain) / 0.72; System.out.printf("CDSWEEP dm=%.2f drogueCd=%.2f drogue2x=%.2f main2x@0.65=%.2f @0.72=%.2f @0.80=%.2f v=%.1f%n", dm, cd, 2 * r.load(r.dep, aNew) / 0.72 * cd, 2 * q * 0.65, 2 * q * 0.72, 2 * q * 0.80, r.airspeed(r.depMain)); System.out.flush(); }

        // 2. 備援計時器：主傘不開，看何時降到 472 / 300 m（472 = 340 + 最高點可能偏低 132 m）
        double fast472 = 1e9, fast300 = 1e9, slow300 = 0;
        Run slow = null, fast = null;
        String slowTag = "", fastTag = "";
        for (double[] w : new double[][] {CALM, DESIGN})
            for (double from : new double[] {90, 270})
                for (double dm : new double[] {-0.8348, 0.8348})
                    for (double delay : new double[] {0.96, 2.6})
                        for (double cd : new double[] {0.65, 0.80}) {
                            if (w == CALM && from == 270) continue;
                            Run r = sim(w, from, 4, dm, delay, NEW, cd, never, 0);
                            double t472 = r.timeAt(472), t300 = r.timeAt(300);
                            String tag = String.format("top=%.1f from=%.0f dm=%.3f delay=%.2f cd=%.2f", w[3], from, dm, delay, cd);
                            if (t472 < fast472) { fast472 = t472; fast = r; fastTag = tag; }
                            fast300 = Math.min(fast300, t300);
                            if (t300 > slow300) { slow300 = t300; slow = r; slowTag = tag; }
                        }
        double T = Math.floor(fast472 / 5) * 5;
        System.out.printf("TIMER fast300=%.1f slow300=%.1f fast472=%.1f -> T=%.0f%n", fast300, slow300, fast472, T);
        System.out.printf("TIMER fast case [%s] alt@T=%.0f (apogee error -132: %.0f) impactNoMain=%.1f%n", fastTag,
            fast.at(FlightDataType.TYPE_ALTITUDE, T), fast.at(FlightDataType.TYPE_ALTITUDE, T) - 132, fast.flight);
        System.out.printf("TIMER slow case [%s] alt@T=%.0f (apogee error +149: %.0f)%n", slowTag,
            slow.at(FlightDataType.TYPE_ALTITUDE, T), slow.at(FlightDataType.TYPE_ALTITUDE, T) + 149);
        System.out.flush();

        // 3. 落點（設計風況，八個風向）：現行傘 300 m、小傘 300 m、小傘且主傘在 T 開
        for (double from = 0; from < 360; from += 45) {
            Run[] rs = { sim(DESIGN, from, 4, 0, 2.6, oldD, 0.72, null, 0),
                         sim(DESIGN, from, 4, 0, 2.6, NEW, 0.72, null, 0),
                         sim(DESIGN, from, 4, 0, 2.6, NEW, 0.72, launch, T) };
            String[] tags = {"old300", "new300", "newTimer"};
            for (int i = 0; i < 3; i++) {
                double[] p = eastNorth(rs[i]);
                System.out.printf("DRIFT from=%.0f %s east=%.0f north=%.0f dist=%.0f in=%b%n", from, tags[i], p[0], p[1], Math.hypot(p[0], p[1]), inside(p[0], p[1]));
            }
            System.out.flush();
        }
        System.exit(0);
    }
}
