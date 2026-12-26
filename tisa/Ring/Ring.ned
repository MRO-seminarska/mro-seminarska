package Ring;

import inet.node.ethernet.EthernetHost;
import inet.node.ethernet.EthernetSwitch;
import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;
import ned.DatarateChannel;
import inet.common.scenario.ScenarioManager;	// za 3. tocko analize

network EthRing
{
    parameters:
        @display("bgb=650,450");

    submodules:
        visualizer: IntegratedCanvasVisualizer {
            @display("p=70,80");
        }

        // 4 stikala v obroču
        ethernetSwitch0: EthernetSwitch {
            hasStp = true;
            @display("p=380,140");
        }
        ethernetSwitch1: EthernetSwitch {
            hasStp = true;
            @display("p=480,225");
        }
        ethernetSwitch2: EthernetSwitch {
            hasStp = true;
            @display("p=380,310");
        }
        ethernetSwitch3: EthernetSwitch {
            hasStp = true;
            @display("p=280,225");
        }

        // 4 EthernetHost vozlišča
        server: EthernetHost {
            @display("p=380,55");
        }
        ethernetHost1: EthernetHost {
            @display("p=580,225");
        }
        ethernetHost2: EthernetHost {
            @display("p=380,395");
        }
        ethernetHost3: EthernetHost {
            @display("p=180,225");
        }

        scenarioManager: ScenarioManager {
            @display("p=70,356");
        }
    connections:
        // Obroč stikal
        ethernetSwitch0.ethg++ <--> DatarateChannel <--> ethernetSwitch1.ethg++;
        ethernetSwitch1.ethg++ <--> DatarateChannel <--> ethernetSwitch2.ethg++;
        ethernetSwitch2.ethg++ <--> DatarateChannel <--> ethernetSwitch3.ethg++;
        ethernetSwitch3.ethg++ <--> DatarateChannel <--> ethernetSwitch0.ethg++;

        // Povezave odjemalcev na stikala (EthernetHost ima samo ethg, brez ++)
        server.ethg <--> DatarateChannel <--> ethernetSwitch0.ethg++;
        ethernetHost1.ethg <--> DatarateChannel <--> ethernetSwitch1.ethg++;
        ethernetHost2.ethg <--> DatarateChannel <--> ethernetSwitch2.ethg++;
        ethernetHost3.ethg <--> DatarateChannel <--> ethernetSwitch3.ethg++;
}
