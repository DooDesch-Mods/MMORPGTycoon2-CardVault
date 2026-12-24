#pragma once
#include <algorithm>
#include <cstddef>
#include <string>
#include <vector>

// Timing of the window effects. Every function maps elapsed seconds to what one frame shows, so the
// window code holds start times only and the timing is testable without the game.
namespace vault::fx {
// Frame of a one-shot strip, or -1 before the start and after the last frame.
inline int once(double elapsed,double fps,int count){
  if(elapsed<0||fps<=0||count<=0)return -1;
  auto frame=elapsed*fps;return frame>=count?-1:int(frame);
}
// Frame of an endless strip.
inline int loop(double elapsed,double fps,int count){
  if(elapsed<0||fps<=0||count<=0)return 0;
  return int(static_cast<unsigned long long>(elapsed*fps)%static_cast<unsigned long long>(count));
}
// Frame of an endless strip that runs forward and back: 0 1 2 1 0 1 2 ...
inline int breathe(double elapsed,double fps,int count){
  if(count<2)return 0;
  int step=loop(elapsed,fps,count*2-2);return step<count?step:count*2-2-step;
}
// Rows of a list that already dropped in.
inline int cascade(double elapsed,double interval,int count){
  if(elapsed<0)return 0;
  if(interval<=0||elapsed>=interval*count)return count;
  return (std::min)(count,int(elapsed/interval)+1);
}
// Leading part of a text while it types itself in. Never ends inside a UTF-8 character.
inline std::string typed(const std::string& text,double elapsed,double bytes_per_second){
  if(elapsed<0)return {};
  auto wanted=elapsed*bytes_per_second;if(wanted>=double(text.size()))return text;
  auto end=size_t(wanted);while(end>0&&(static_cast<unsigned char>(text[end])&0xc0)==0x80)--end;
  return text.substr(0,end);
}
// Slot-machine pick: the highlight hops through the rows, slows down and stops on the target.
struct Roll{
  std::vector<double> hops; // time of each hop; the highlight rests on the target from the last one
  int count=0,target=0;
  double end()const{return hops.empty()?0:hops.back();}
  int hop(double elapsed)const{return int(std::upper_bound(hops.begin(),hops.end(),elapsed)-hops.begin())-1;}
  int row(double elapsed)const{
    auto index=(std::max)(0,hop(elapsed));auto left=int(hops.size())-1-index;
    return count<1?0:((target-left)%count+count)%count;
  }
  // One frame longer than the last hop, so the winner is seen before its card loads.
  bool done(double elapsed)const{return elapsed>=end()+0.25;}
};
inline Roll roll(int count,int target,int hops=16){
  Roll result;result.count=count;result.target=target;
  double at=0;for(int i=0;i<hops;++i){result.hops.push_back(at);double part=double(i)/hops;at+=0.035+0.2*part*part*part;}
  return result;
}
}
