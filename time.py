"""
Timetable Scheduler - Interactive Version (with defaults)
---------------------------------------------------------
Defaults:
- Days: Monday to Friday
- Time slots: 9-10, 10-11, 11-12, 1-2, 2-3, 3-4

Asks the user for:
- Subjects
- Faculties
- Classrooms
- Batches & their subjects

Then builds a clash-free timetable automatically.
"""

from dataclasses import dataclass
from typing import List, Dict, Optional
import csv

# ---------------------- Data Classes ----------------------
@dataclass
class Subject:
    id: str
    name: str
    weekly_classes: int
    type: str = "theory"
    lab_capacity: int = 30

@dataclass
class Faculty:
    id: str
    name: str
    subjects: List[str]

@dataclass
class Classroom:
    id: str
    name: str
    capacity: int
    type: str = "theory"

@dataclass
class Batch:
    id: str
    name: str
    size: int

@dataclass
class Slot:
    subject_id: str
    faculty_id: str
    classroom_id: str
    note: Optional[str] = None

# ---------------------- Scheduler ------------------------
class TimetableScheduler:
    def __init__(self, batches, subjects, faculties, classrooms, days, hours):
        self.batches = {b.id: b for b in batches}
        self.subjects = {s.id: s for s in subjects}
        self.faculties = {f.id: f for f in faculties}
        self.classrooms = {c.id: c for c in classrooms}
        self.days = days
        self.hours = hours

        self.timetable = {
            b.id: {d: {h: None for h in hours} for d in days} for b in batches
        }

    def is_faculty_available(self, faculty_id, day, hour, prev_hour):
        # Check if faculty is available in the current hour
        is_current_slot_free = all(
            self.timetable[b][day][hour] is None or self.timetable[b][day][hour].faculty_id != faculty_id
            for b in self.timetable
        )
        if not is_current_slot_free:
            return False

        # Check if faculty was busy in the previous hour
        if prev_hour:
            for b in self.timetable:
                prev_slot = self.timetable[b][day].get(prev_hour)
                if prev_slot and prev_slot.faculty_id == faculty_id:
                    return False
        
        return True

    def is_classroom_available(self, classroom_id, day, hour):
        return all(
            self.timetable[b][day][hour] is None or self.timetable[b][day][hour].classroom_id != classroom_id
            for b in self.timetable
        )

    def is_batch_slot_free(self, batch_id, day, hour):
        return self.timetable[batch_id][day][hour] is None

    def schedule(self, batch_subject_map: Dict[str, List[str]]) -> bool:
        tasks = self.build_tasks(batch_subject_map)
        return self._assign_task(tasks, 0)

    def build_tasks(self, batch_subject_map):
        tasks = []
        for batch_id, subject_ids in batch_subject_map.items():
            batch_size = self.batches[batch_id].size
            for sid in subject_ids:
                subj = self.subjects[sid]
                if subj.type == "lab":
                    groups = -(-batch_size // subj.lab_capacity)
                    for g in range(groups):
                        tasks.append({"batch": batch_id, "subject": sid, "is_lab": True, "group": g + 1, "groups": groups})
                else:
                    for i in range(subj.weekly_classes):
                        tasks.append({"batch": batch_id, "subject": sid, "is_lab": False})
        tasks.sort(key=lambda x: 0 if x["is_lab"] else 1)
        return tasks

    def _assign_task(self, tasks, index):
        if index == len(tasks):
            return True
        task = tasks[index]
        batch_id = task["batch"]
        subj = self.subjects[task["subject"]]
        required_type = "lab" if task["is_lab"] else "theory"
        required_capacity = subj.lab_capacity if task["is_lab"] else self.batches[batch_id].size

        for day in self.days:
            for i, hour in enumerate(self.hours):
                prev_hour = self.hours[i-1] if i > 0 else None
                
                if not self.is_batch_slot_free(batch_id, day, hour):
                    continue

                available_faculty = [
                    f for f in self.faculties.values()
                    if subj.id in f.subjects and self.is_faculty_available(f.id, day, hour, prev_hour)
                ]
                if not available_faculty:
                    continue

                available_rooms = [
                    c for c in self.classrooms.values()
                    if c.type == required_type and c.capacity >= required_capacity and self.is_classroom_available(c.id, day, hour)
                ]
                if not available_rooms:
                    continue

                for fac in available_faculty:
                    for room in available_rooms:
                        note = f"Group {task['group']}/{task['groups']}" if task["is_lab"] else None
                        self.timetable[batch_id][day][hour] = Slot(subj.id, fac.id, room.id, note)
                        if self._assign_task(tasks, index + 1):
                            return True
                        self.timetable[batch_id][day][hour] = None
        return False

    def print_timetable(self):
        for b in self.timetable:
            print(f"\nTimetable for {self.batches[b].name}")
            print("\t" + "\t".join(self.hours))
            for d in self.days:
                row = [d]
                for h in self.hours:
                    s = self.timetable[b][d][h]
                    if s:
                        subj = self.subjects[s.subject_id].name
                        fac = self.faculties[s.faculty_id].name
                        room = self.classrooms[s.classroom_id].name
                        note = f" ({s.note})" if s.note else ""
                        row.append(f"{subj}\n{fac}\n{room}{note}")
                    else:
                        row.append("-")
                print("\t".join(row))

    def export_csv(self):
        for b in self.timetable:
            filename = f"timetable_{b}.csv"
            with open(filename, "w", newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Day/Hour"] + self.hours)
                for d in self.days:
                    row = [d]
                    for h in self.hours:
                        s = self.timetable[b][d][h]
                        if s:
                            subj = self.subjects[s.subject_id].name
                            fac = self.faculties[s.faculty_id].name
                            room = self.classrooms[s.classroom_id].name
                            note = f" ({s.note})" if s.note else ""
                            row.append(f"{subj} | {fac} | {room}{note}")
                        else:
                            row.append("")
                    writer.writerow(row)
            print(f"✅ CSV exported: {filename}")

# ---------------------- Interactive Input ------------------------
def get_user_inputs():
    # Default days and hours
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    hours = ["9-10", "10-11", "11-12", "1-2", "2-3", "3-4"]

    # Subjects
    subjects = []
    n_sub = int(input("Number of subjects: "))
    for i in range(n_sub):
        sid = f"S{i+1}"
        name = input(f"Subject {i+1} name: ")
        wc = int(input(f"Weekly classes for {name}: "))
        stype = input(f"Type (theory/lab) for {name}: ").strip().lower()
        cap = int(input(f"Lab group size (only if lab, else 0): ")) if stype == "lab" else 0
        subjects.append(Subject(sid, name, wc, stype, cap))

    # Show subjects with IDs
    print("\nSubject IDs:")
    for s in subjects:
        print(f"{s.id}: {s.name}")

    # Faculties
    faculties = []
    n_fac = int(input("\nNumber of faculties: "))
    for i in range(n_fac):
        fid = f"F{i+1}"
        name = input(f"Faculty {i+1} name: ")
        subj_ids = input(f"Subjects they can teach (IDs comma-separated): ").split(",")
        faculties.append(Faculty(fid, name, [s.strip() for s in subj_ids]))

    # Classrooms
    classrooms = []
    n_cls = int(input("\nNumber of classrooms/labs: "))
    for i in range(n_cls):
        cid = f"C{i+1}"
        name = input(f"Classroom {i+1} name: ")
        cap = int(input(f"Capacity: "))
        ctype = input(f"Type (theory/lab): ").strip().lower()
        classrooms.append(Classroom(cid, name, cap, ctype))

    # Batches
    batches = []
    batch_subject_map = {}
    n_batch = int(input("\nNumber of batches: "))
    for i in range(n_batch):
        bid = f"B{i+1}"
        bname = input(f"Batch {i+1} name: ")
        size = int(input(f"Batch size: "))
        batches.append(Batch(bid, bname, size))
        subj_list = input(f"Subjects for {bname} (IDs comma-separated): ").split(",")
        batch_subject_map[bid] = [s.strip() for s in subj_list]

    return days, hours, subjects, faculties, classrooms, batches, batch_subject_map

# ---------------------- Run Program ------------------------
if __name__ == "__main__":
    days, hours, subjects, faculties, classrooms, batches, batch_subject_map = get_user_inputs()

    scheduler = TimetableScheduler(batches, subjects, faculties, classrooms, days, hours)
    if scheduler.schedule(batch_subject_map):
        print("\n✅ Timetable scheduled successfully!\n")
        scheduler.print_timetable()
        scheduler.export_csv()
    else:
        print("\n❌ Could not generate a complete timetable. Try adjusting inputs.\n")