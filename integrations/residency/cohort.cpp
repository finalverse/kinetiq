// Disposable streaming projection. Never opens an existing world or accepts a path.
#include "finalverse/anima.h"
#include "finalverse/civilization_os.h"
#include "finalverse/fvp.h"
#include "finalverse/souls.h"
#include <algorithm>
#include <cmath>
#include <cstring>
#include <iostream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace std;
#define CHECK(x) if (!(x)) throw runtime_error(to_string(__LINE__))
#define CALL(x) CHECK((x)==FV_OK)
string token() {
  string s;
  CHECK(cin >> s && s.size()==32 && s.find_first_not_of("0123456789abcdef")==string::npos);
  return s;
}
struct Cell {
  fv_civ *cell{};
  fv_anima *town{};
  fv_souls *souls{};
  ~Cell() {
    if (souls) fv_souls_destroy(souls);
    if (town) fv_anima_destroy(town);
    if (cell) fv_civ_destroy(cell);
  }
  void run() {
    const string world=token();
    uint32_t n;
    CHECK(cin >> n && n>0 && n<=FV_CIV_CAPACITY);
    const bool minds=n<=FV_SOULS_MAX;
    CALL(fv_civ_create(FV_CIV_ABI,world.c_str(),&cell));
    fv_anima_config cfg{sizeof(cfg),0,61,1080,65536};
    CALL(fv_anima_create(&cfg,&town));
    fv_anima_place pier{sizeof(pier),FV_ANIMA_PLACE_HOME,0,0,0,n};
    strcpy(pier.name,"Jetty");
    uint32_t id=0;
    CALL(fv_anima_add_place(town,&pier,&id));
    vector<fv_soul_persona> persons(n);
    vector<string> keys;
    set<string> seen;
    for(uint32_t i=0;i<n;i++){
      string key=token(),name="Adult"+to_string(i+1);
      CHECK(seen.insert(key).second);
      keys.push_back(key);
      fv_civ_being b{sizeof(b),i+1,FV_CIV_RESIDENT,FV_CIV_WALK|FV_CIV_NOTICE|FV_CIV_BEACON|FV_CIV_LOCAL_MIND};
      strcpy(b.key,key.c_str());
      strcpy(b.species,"synthetic");
      strcpy(b.form,"kinetiq");
      CALL(fv_civ_register(cell,&b));
      fv_civ_being resolved{sizeof(resolved)};
      CALL(fv_civ_resolve(cell,b.key,&resolved));
      CHECK(resolved.id==i+1);
      fv_anima_resident r{sizeof(r),1,1};
      strcpy(r.name,name.c_str());
      fill(begin(r.skills),end(r.skills),500);
      fill(begin(r.needs),end(r.needs),900);
      CALL(fv_anima_add_resident(town,&r,&id));
      CHECK(id==i+1);
      persons[i]={sizeof(fv_soul_persona),id,25+i%42};
      strcpy(persons[i].name,r.name);
      strcpy(persons[i].occupation,"Passenger");
    }
    if(minds){
      fv_souls_config sc{sizeof(sc),FV_SOULS_OFFLINE,"minds",world.c_str(),2,4,1};
      CALL(fv_souls_create(&sc,persons.data(),n,nullptr,&souls));
    }
    cout<<"cohort/2 "<<world<<" "<<n<<" "<<minds;
    for(auto &key:keys) cout<<" "<<key;
    cout<<endl;
    vector<fv_civ_sample> samples(n);
    vector<uint8_t> buf(256+n*160), wire(buf.size()+256);
    uint64_t tick=0,target;
    while(cin >> target){
      uint32_t a,b;
      CHECK(target>tick && target<=10080 && cin>>a>>b && a<=n && b<=n && bool(a)==bool(b));
      fvp_writer w;
      CHECK(fvp_writer_init(&w,buf.data(),buf.size())==FVP_OK);
      CHECK(fvp_put_u64(&w,1,target)==FVP_OK);
      uint32_t present=0;
      for(uint32_t i=0;i<n;i++){
        int active;
        double x,y;
        CHECK(token()==keys[i] && cin>>active>>x>>y && (active==0||active==1));
        CHECK(isfinite(x)&&isfinite(y)&&abs(x)<1000&&abs(y)<1000);
        samples[i]={i+1,active?FV_CIV_RECEPTIVE:FV_CIV_ABSENT,active?1u:0u};
        present+=active;
        uint8_t row[160];
        fvp_writer record;
        CHECK(fvp_writer_init(&record,row,sizeof(row))==FVP_OK);
        CHECK(fvp_put(&record,1,FVP_TEXT,0,keys[i].data(),32)==FVP_OK);
        CHECK(fvp_put_f64(&record,2,x)==FVP_OK && fvp_put_f64(&record,3,y)==FVP_OK);
        CHECK(fvp_put_u64(&record,4,active)==FVP_OK);
        CHECK(fvp_put(&w,2,FVP_RECORD,FVP_REPEATED,row,record.size)==FVP_OK);
      }
      while(tick<target){
        CALL(fv_anima_step(town,1));
        fv_anima_stats stats{sizeof(stats)};
        CALL(fv_anima_get_stats(town,&stats));
        ++tick;
        CHECK(stats.tick==tick && stats.residents==n && !stats.events_dropped);
        CALL(fv_civ_observe(cell,tick,stats.day,stats.minute_of_day,samples.data(),n));
        if(souls && tick==target){
          for(uint32_t i=0;i<n;i++) if(samples[i].site){
            fv_soul_scene s{sizeof(s),i+1,tick,stats.day,stats.minute_of_day,1,0,850};
            strcpy(s.place,"Jetty");
            strcpy(s.activity,"waiting");
            CALL(fv_souls_perceive(souls,&s));
          }
          CALL(fv_souls_step(souls,100.+tick));
        }
      }
      if(a) { CALL(fv_civ_signal(cell,a,b,tick)); }
      fvp_header h{1,0,0,1,1,1,0,tick,{0}};
      size_t size=0;
      CHECK(fvp_frame_encode(&h,buf.data(),w.size,wire.data(),wire.size(),&size)==FVP_OK);
      fv_civ_time now{};
      CALL(fv_civ_clock(cell,&now));
      CHECK(now.tick==tick);
      cout<<tick<<" "<<n<<" "<<present<<" "<<size<<" "<<a<<" "<<b<<endl;
    }
  }
};
}
int main() try {
  Cell().run();
} catch(const std::exception &e) {
  std::cerr<<"Cohort constraint "<<e.what()<<"\n";
  return 1;
}
