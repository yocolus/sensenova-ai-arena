// c++ -O2 -std=c++17 -I /path/to/boomerang/workspace recall.cpp -o recall
// ./recall path/to/tournament/hidden/icefloes.txt ep11_07_ffa_vs_hdsk.txt
// 离线回放对照。固定全部输入，仅在选定的召回起手后 11 步让 3 号位空操作。每次只测试一个起点，观察止于该次引导结束或原片结束。
#include "dart.hpp"
#include <fstream>
#include <sstream>
#include <array>
#include <stdexcept>
using namespace std;
using namespace dart;
int main(int argc,char**argv){
 if(argc!=3)return 2;
 ifstream mapfile(argv[1]),r(argv[2]);ostringstream m;m<<mapfile.rdbuf();Map map;
 if(!r||!parse_map(m.str(),map).empty())return 3;
 auto M=make_shared<const Map>(map);
 Config cfg;cfg.mode=1;
 vector<array<Action,4>> inputs; vector<string> states; vector<int> starts;
 string expected,line;
 while(getline(r,line)){
  if(!line.empty()&&line.back()=='\r')line.pop_back();
  if(line.rfind("S ",0)==0) states.push_back(line+"\n");
  if(line.rfind("A ",0)==0){
   istringstream is(line); char a;int t;is>>a>>t;if(t!=(int)inputs.size())return 4;
   array<Action,4> u;
   for(auto& v:u)if(!(is>>a>>v.mx>>v.my>>v.act>>v.ax>>v.ay>>v.msg)||a!='|')return 5;
   inputs.push_back(u);
  }
  if(line.rfind("E ",0)==0){expected+=line+"\n";istringstream is(line);char a;int t,p;string e;is>>a>>t>>e>>p;if(e=="RECALL"&&p==3)starts.push_back(t);}
  if(line.rfind("END ",0)==0||line.rfind("RESULT ",0)==0)expected+=line+"\n";
 }
 if(inputs.size()!=164||states.size()!=164||starts.size()!=11)return 6;
 for(int index=-1;index<(int)starts.size();index++){
  int start=index<0?-1:starts[index],stop=index<0?163:std::min(163,start+11);
  Game g(cfg,M,true,62007);size_t ev=0;string log;
  for(int t=0;t<=stop && !g.over;t++){
   if((index<0||t<=start)&&replay_state(g)!=states[t])throw runtime_error("state mismatch "+to_string(t));
   auto acts=inputs[t];if(index>=0&&t>start) acts[3]=Action{};
   g.step(acts.data());
   if(index>=0&&t>=start){
    cout<<"pose "<<start<<" "<<t<<" "<<g.p[3].x<<" "<<g.p[3].y<<" "<<g.d[0].x<<" "<<g.d[0].y<<" "<<int(g.d[0].st)<<" "<<g.p[3].alive<<"\n";
   }
   for(;ev<g.events.size();ev++){
    auto s=replay_event(g.events[ev]);log+=s;
    if(index>=0&&t>=start)cout<<"case "<<start<<" "<<s;
   }
  }
  if(index<0){
    if(log+replay_end(g)!=expected) throw runtime_error("baseline event/result mismatch");
    cout<<"全部 164 步状态、事件和结果一致\n"<<replay_end(g);
  }
 }
}
