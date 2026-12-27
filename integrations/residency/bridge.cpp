// Single command in an isolated staging directory. Only the host can commit it.
#include "finalverse/anima.h"
#include "finalverse/civilization_os.h"
#include "finalverse/conductor.h"
#include "finalverse/fvp.h"
#include "finalverse/souls.h"
#include "finalverse/worldline.h"
#include "mutsea/shadow.h"
#include "spatialdb/native.h"
#include "storm/genesis/procedural.h"

#include <algorithm>
#include <array>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace std;
void require(bool ok, int line) {
  if (!ok) throw runtime_error("native contract at line " + to_string(line));
}
#define VERIFY(x) require((x), __LINE__)
#define CALL(x) VERIFY((x) == FV_OK)
#define PUT(x) VERIFY((x) == FVP_OK)

vector<char> read_file(const char *path) {
  ifstream in(path, ios::binary);
  VERIFY(in.good());
  return {istreambuf_iterator<char>(in), {}};
}
void write_file(const char *path, const void *bytes, size_t n) {
  ofstream out(path, ios::binary);
  out.write(static_cast<const char *>(bytes), n);
  out.close();
  VERIFY(out.good());
}
fv_uuid uuid(const string &key) {
  VERIFY(key.size() == 32 && key.find_first_not_of("0123456789abcdef") == string::npos);
  fv_uuid result{};
  for (int i=0;i<16;i++) result.bytes[i]=stoul(key.substr(i*2,2),nullptr,16);
  return result;
}
constexpr const char* names[] = {"Iris", "Ren"};
struct Edition {
  fv_civ *cell{};
  fv_anima *town{};
  fv_souls *minds{};
  ms_shadow *space{};
  fv_uuid world,region,ids[2];
  ms_motion positions[2]{};
  uint64_t step;
  uint32_t gestures[2]{};
  bool present;

  ~Edition() {
    if (cell) fv_civ_destroy(cell);
    if (town) fv_anima_destroy(town);
    if (minds) fv_souls_destroy(minds);
    if (space) ms_shadow_close(space);
  }
  void start(const string &key, const string &a, const string &b) {
    world=uuid(key);
    region=world;
    region.bytes[15]^=1;
    ids[0]=uuid(a);
    ids[1]=uuid(b);
    CALL(fv_civ_create(FV_CIV_ABI,key.c_str(),&cell));
    VERIFY(fv_anima_abi_version()==FV_ANIMA_ABI_VERSION && fv_sdk_abi_version()==1);
    fv_anima_config cfg{sizeof(cfg),0,715,980,1024};
    CALL(fv_anima_create(&cfg,&town));
    fv_soul_persona persons[2]{};
    for (unsigned i=0;i<2;i++) {
      fv_civ_being r{sizeof(r),i+1,FV_CIV_RESIDENT,FV_CIV_NOTICE|FV_CIV_BEACON|FV_CIV_LOCAL_MIND};
      strcpy(r.key,(i?b:a).c_str());
      strcpy(r.species,"synthetic");
      strcpy(r.form,"kinetiq");
      CALL(fv_civ_register(cell,&r));
      fv_civ_being found{sizeof(found)};
      CALL(fv_civ_resolve(cell,r.key,&found));
      VERIFY(found.id==r.id);
      persons[i]={sizeof(fv_soul_persona),r.id,32+i};
      strcpy(persons[i].name,names[i]);
      strcpy(persons[i].occupation,i?"Maker":"Surveyor");
    }
    fv_souls_config config{sizeof(config),FV_SOULS_OFFLINE,"minds",key.c_str(),2,4,1};
    CALL(fv_souls_create(&config,persons,2,nullptr,&minds));
    if (step>1) {
      auto snapshot=read_file("cell");
      CALL(fv_civ_restore(cell,snapshot.data(),snapshot.size()));
      auto saved=read_file("town");
      CALL(fv_anima_restore(town,reinterpret_cast<uint8_t*>(saved.data()),saved.size()));
      CALL(ms_shadow_restore("region.db",&space));
    } else {
      fv_anima_place p{sizeof(p),FV_ANIMA_PLACE_HOME,8000,8000,0,2};
      strcpy(p.name,"Pier");
      uint32_t id;
      CALL(fv_anima_add_place(town,&p,&id));
      VERIFY(id==1);
      ms_shadow_config sc{sizeof(sc),30,2,world,region,16,16,-1,10};
      CALL(ms_shadow_create(&sc,&space));
      for(unsigned i=0;i<2;i++){
        fv_anima_resident r{sizeof(r),1,1};
        strcpy(r.name,names[i]);
        fill(begin(r.needs),end(r.needs),900);
        fill(begin(r.skills),end(r.skills),500);
        CALL(fv_anima_add_resident(town,&r,&id));
        VERIFY(id==i+1);
        ms_motion body{};
        body.owner=ids[i];
        body.entity=ids[i];
        body.entity.bytes[0]^=0x80;
        body.position[0]=i?8.85:7.15;
        body.position[1]=8;
        body.revision=1;
        CALL(ms_shadow_seed(space,&body));
      }
    }
    VERIFY(ms_shadow_tick(space)==step-1 && ms_shadow_count(space)==2);
    CALL(ms_shadow_step(space,1));
    for (int i=0;i<2;i++) {
      ms_motion m{};
      CALL(ms_shadow_entity(space,i,&m));
      unsigned index=memcmp(&m.owner,&ids[0],16)?1:0;
      VERIFY(!memcmp(&m.owner,&ids[index],16));
      positions[index]=m;
    }
  }

  uint64_t observe(bool meet) {
    if (meet) for (unsigned i=1;i<=2;i++){
      fv_anima_intent intent{sizeof(intent),i,FV_ANIMA_GOAL_SOCIALIZE,1,3-i,0,step+60};
      uint32_t reason;
      CALL(fv_anima_propose_intent(town,&intent,&reason));
      VERIFY(reason==FV_ANIMA_ACCEPTED);
    }
    CALL(fv_anima_step(town,1));
    fv_anima_stats stats{sizeof(stats)};
    CALL(fv_anima_get_stats(town,&stats));
    VERIFY(stats.tick==step && stats.residents==2 && !stats.events_dropped);
    fv_civ_sample samples[2]{};
    for(unsigned i=1;i<=2;i++){
      fv_anima_resident_info person{sizeof(person)};
      CALL(fv_anima_get_resident(town,i,&person));
      VERIFY(person.home==1 && !strcmp(person.name,names[i-1]));
      samples[i-1]={i,present?FV_CIV_RECEPTIVE:FV_CIV_ABSENT,present?1u:0u};
      if(!present) continue;
      fv_soul_scene scene{sizeof(scene),i,step,stats.day,stats.minute_of_day,1,0,
                          person.needs[FV_ANIMA_REST]};
      strcpy(scene.place,"Pier");
      strcpy(scene.activity,meet?"meeting":"waiting");
      if(meet) {scene.nearby[0]=3-i;scene.nearby_count=1;}
      CALL(fv_souls_perceive(minds,&scene));
    }
    CALL(fv_civ_observe(cell,step,stats.day,stats.minute_of_day,samples,2));
    if(present) CALL(fv_souls_step(minds,double(step)+100));
    for(unsigned i=1;i<=2;i++){
      fv_soul_view v{sizeof(v)};
      CALL(fv_souls_view(minds,i,&v));
      VERIFY(!v.quarantined);
      gestures[i-1]=v.gesture;
      if(meet){
        fv_social_window window{sizeof(window)};
        CALL(fv_souls_availability(minds,i,3-i,&window));
        VERIFY(window.answer==FV_SOCIAL_OPEN && v.gesture==FV_SOUL_NOD);
      }
    }
    if(meet) CALL(fv_civ_signal(cell,1,2,step));
    fv_civ_link observed{};
    CALL(fv_civ_contact(cell,1,2,&observed));
    return observed.count;
  }

  void save() {
    uint32_t n=0;
    VERIFY(fv_civ_snapshot(cell,nullptr,0,&n)==FV_LIMIT);
    vector<char> bytes(n);
    CALL(fv_civ_snapshot(cell,bytes.data(),n,&n));
    write_file("cell",bytes.data(),n);
    uint64_t size=0;
    VERIFY(fv_anima_snapshot(town,nullptr,0,&size)==FV_LIMIT);
    vector<uint8_t> payload(size);
    CALL(fv_anima_snapshot(town,payload.data(),size,&size));
    write_file("town",payload.data(),size);
    CALL(ms_shadow_checkpoint(space,"region.db"));
  }

  // FVP projection of this test host's checkpoint. No live command or external journal.
  void project(const string &kind) const {
    uint8_t payload[4096], wire[8192], block[512];
    fvp_writer w, sub;
    PUT(fvp_writer_init(&w,payload,sizeof(payload)));
    fv_digest src{};
    CALL(fv_anima_state_hash(town,src.bytes));
    PUT(fvp_put(&w,1,FVP_BYTES,0,&world,16));
    PUT(fvp_put(&w,2,FVP_BYTES,0,&region,16));
    PUT(fvp_put(&w,3,FVP_TEXT,0,"Pier",4));
    PUT(fvp_put_u64(&w,4,step));
    PUT(fvp_put(&w,5,FVP_BYTES,0,&src,32));
    PUT(fvp_put(&w,6,FVP_TEXT,0,"region-z-up-metres",18));
    if(present) for(unsigned i=0;i<2;i++) {
      PUT(fvp_writer_init(&sub,block,sizeof(block)));
      PUT(fvp_put(&sub,1,FVP_BYTES,0,&ids[i],16));
      PUT(fvp_put(&sub,2,FVP_BYTES,0,&positions[i].entity,16));
      PUT(fvp_put(&sub,3,FVP_TEXT,0,names[i],strlen(names[i])));
      for(int j=0;j<3;j++) PUT(fvp_put_f64(&sub,4+j,positions[i].position[j]));
      PUT(fvp_put(&w,10,FVP_RECORD,FVP_REPEATED,block,sub.size));
    }
    PUT(fvp_writer_init(&sub,block,sizeof(block)));
    PUT(fvp_put_u64(&sub,1,step));
    PUT(fvp_put(&sub,2,FVP_BYTES,0,&src,32));
    PUT(fvp_put(&sub,3,FVP_TEXT,0,kind.data(),kind.size()));
    PUT(fvp_put(&w,12,FVP_RECORD,FVP_REPEATED,block,sub.size));
    fvp_header header{1,0,0,1,1,1,0,step,{0}};
    size_t n;
    PUT(fvp_frame_encode(&header,payload,w.size,wire,sizeof(wire),&n));
    fv_session *session=nullptr;
    CALL(fv_session_open_snapshot(wire,n,&session));
    fv_world_info info{};
    CALL(fv_session_world(session,0,&info));
    VERIFY(info.residents==(present?2u:0u));
    fv_event_info event{};
    fv_history_window window{};
    CALL(fv_worldline_after(session,&world,step-1,&event,1,&window));
    VERIFY(window.written==1 && !window.gap && window.next_sequence==step &&
           kind==event.kind && window.verification==FV_HISTORY_REFERENCE_ONLY);
    fv_session_close(session);
    write_file("view.fvp",wire,n);
  }
};

// Renderable light proposal with a bounded, typed rehearsal. No installation grant.
void lamps(const Edition &e, uint64_t lease, bool portable) {
  fc_owner *owner=nullptr;
  VERIFY(fc_create(FC_ABI,&owner)==FC_OK);
  uint64_t worldKey=0;
  memcpy(&worldKey,e.world.bytes,sizeof(worldKey));
  fc_scope scope{sizeof(scope),FC_ABI,1,lease,worldKey,worldKey,1,1,1,e.step,
                 e.step,e.step,e.step,1,lease+1000,2,FC_LIGHTS};
  fc_request request{sizeof(request),FC_ABI,FC_LIGHTS,1,1,2,2,e.step,e.step,e.step+10,e.step-1,1,1};
  uint64_t attempt=0;
  VERIFY(fc_prepare(owner,&scope,&request,lease,&attempt)==FC_OK);
  fc_view view{sizeof(view),FC_ABI};
  VERIFY(fc_observe(owner,&scope,lease,&view)==FC_OK && view.attempt==attempt);
  VERIFY(fc_check(&scope,scope.lease,0,0)==FC_STALE);
  fc_destroy(owner);

  storm::genesis::Node node{};
  node.id="pier.lamps";
  node.kind="lamps";
  node.seed=715;
  node.num["glow"]=5;
  node.points={{-2.6,-1.0},{2.6,-1.0}};
  if(portable) node.points={{0,0}};
  auto candidate=storm::genesis::generate(node);
  VERIFY(candidate.ok && candidate.triangles && candidate.triangles<=5000);
  spdb_frame frame{sizeof(frame),e.world,e.region,"east,up,south",1};
  double area=0;
  uint32_t triangles=0;
  ofstream mesh("lamps.obj");
  size_t offset=1;
  for(const auto &m:candidate.meshes) {
    vector<double> points(m.positions.begin(),m.positions.end());
    if(portable) for(double &v:points) v*=.4;
    spdb_mesh_info stats{};
    CALL(spdb_measure_mesh(&frame,points.data(),points.size()/3,m.indices.data(),m.indices.size(),&stats));
    VERIFY(!stats.degenerate_triangles);
    area+=stats.area_square_metres;
    triangles+=stats.triangles;
    mesh<<"g "<<(m.material.emissive[0]>0?"light":"stem")<<"\n";
    for(size_t i=0;i<points.size();i+=3)
      mesh<<"v "<<points[i]<<" "<<points[i+1]<<" "<<points[i+2]<<"\n";
    for(size_t i=0;i<m.indices.size();i+=3)
      mesh<<"f "<<offset+m.indices[i]<<" "<<offset+m.indices[i+1]<<" "<<offset+m.indices[i+2]<<"\n";
    offset+=points.size()/3;
  }
  mesh.close();
  VERIFY(mesh.good() && triangles==candidate.triangles && area>0);
  cout<<",\"design\":{\"triangles\":"<<triangles<<",\"area\":"<<area
      <<",\"geometry\":\""<<storm::genesis::geometry_digest(candidate)<<"\",\"blockers\":[";
  for(size_t i=0;i<node.points.size();i++)
    cout<<(i?",":"")<<"["<<node.points[i][0]<<","<<-node.points[i][1]<<(portable?",1.04,0.28,0,2.12]":",0.5,0.24,0,5.3]");
  cout<<"]}";
}
} // namespace

int main(int argc,char **argv) try {
  VERIFY(argc==8);
  string op=argv[1];
  Edition e{};
  e.step=stoull(argv[5]);
  e.present=string(argv[6])=="1";
  VERIFY(e.step>0 && e.step<=1000000 && op.size()<32 && op.find_first_not_of("abcdefghijklmnopqrstuvwxyz-")==string::npos);
  e.start(argv[2],argv[3],argv[4]);
  auto contacts=e.observe(op=="meet");
  e.save();
  e.project(op);
  cout<<"{\"schema\":\"kinetiq.native/1\",\"tick\":"<<e.step<<",\"contacts\":"<<contacts
      <<",\"gestures\":["<<e.gestures[0]<<","<<e.gestures[1]<<"],\"positions\":[";
  for(unsigned i=0;i<2;i++) {
    const auto &p=e.positions[i];
    cout<<(i?",":"")<<"["<<p.position[0]<<","<<p.position[1]<<","<<p.position[2]<<"]";
  }
  cout<<"]";
  if(op=="design" || op=="portable") lamps(e,stoull(argv[7]),op=="portable");
  cout<<"}\n";
  return 0;
} catch(const std::exception &error) {
  std::cerr<<error.what()<<"\n";
  return 1;
}
