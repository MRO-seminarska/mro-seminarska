package Star;

import inet.node.ethernet.Eth100M;
import inet.node.ethernet.EthernetHost;
import inet.node.ethernet.EthernetSwitch;
import ned.DatarateChannel;			// omogoča spreminjanje hitrosti na povezavi
import inet.visualizer.canvas.integrated.IntegratedCanvasVisualizer;



network EthStar
{
    @display("bgb=836,499");
    types:
    submodules:
        ethernetSwitch: EthernetSwitch {
            @display("p=390,254");
        }
        ethernetHost: EthernetHost {
            @display("p=384,130");
        }
        ethernetHost1: EthernetHost {
            @display("p=542,169");
        }
        ethernetHost2: EthernetHost {
            @display("p=551,342");
        }
        ethernetHost3: EthernetHost {
            @display("p=280,340");
        }
        ethernetHost4: EthernetHost {
            @display("p=266,195");
        }
        server: EthernetHost {
            @display("p=391,386");
        }
        visualizer: IntegratedCanvasVisualizer {
            @display("p=100,100");
        }
    connections:

        ethernetHost2.ethg <--> Eth100M <--> ethernetSwitch.ethg++;
        ethernetHost1.ethg <--> Eth100M <--> ethernetSwitch.ethg++;
        ethernetHost.ethg <--> Eth100M <--> ethernetSwitch.ethg++;
        ethernetHost4.ethg <--> Eth100M <--> ethernetSwitch.ethg++;
        ethernetHost3.ethg <--> Eth100M <--> ethernetSwitch.ethg++;
        server.ethg <--> DatarateChannel <--> ethernetSwitch.ethg++;
}

