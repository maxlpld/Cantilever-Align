// Cantilever Align bench fixture. Millimetres. +Y points toward the upright.
part = "assembly";
chip_plane_compensation = 15;
lens_bore = 48.6;
clear_aperture = 42;
cassette_width = 10;
cassette_length = 50;
pin_bore = 1.8;
$fn = 96;
eps = 0.04;

module slot(x, y, travel, dia, depth, z=-eps) {
    translate([x,y,z]) hull() {
        for (dy=[-travel/2,travel/2]) translate([0,dy,0]) cylinder(d=dia,h=depth);
    }
}
module across_y(x,y,z,d,l) {
    translate([x,y,z]) rotate([-90,0,0]) cylinder(d=d,h=l);
}
module base() {
    difference() {
        union() {
            translate([-78,-62,0]) cube([156,168,12]);
            translate([-32,60,11]) cube([64,37,16]);
        }
        translate([-20.35,68.65,12]) cube([40.7,20.7,16]);
        for (x=[-10,10]) {
            translate([x,79,-eps]) cylinder(d=5.5,h=12+2*eps);
            translate([x,79,-eps]) cylinder(d=10,h=6.5);
        }
        for (x=[-55,55], y=[-43,54]) slot(x,y,8,6.8,13);
        for (x=[-15,15], y=[-29,29]) {
            translate([x,y,-eps]) cylinder(d=4.4,h=13);
            translate([x,y,-eps]) cylinder(d=8.3,h=4,$fn=6);
        }
    }
}
module dock() {
    difference() {
        union() {
            translate([-23,-34,0]) cube([46,68,5]);
            for (x=[-8,5.25]) translate([x,-27,4.98]) cube([2.75,54,5]);
            translate([-8,25.3,4.98]) cube([16,4,5]);
        }
        // Crossed adjustment: bolts shift sideways in these slots.
        for (x=[-15,15],y=[-29,29])
            translate([x,y,0]) rotate([0,0,90]) slot(0,0,8,4.5,6);
        // Horizontal M3 pressure screw and captive hex nut in the right rail.
        translate([5.2,14,7.6]) rotate([0,90,0]) cylinder(d=3.2,h=3.0);
        translate([6.35,14,7.6]) rotate([0,90,0]) cylinder(d=6.35,h=2,$fn=6);
    }
}

module pitch_plane(angle) {
    translate([0,0,9.2]) rotate([angle,0,0]) children();
}
module cassette(angle) {
    difference() {
        union() {
            // 50 x 10 envelope. Recesses either side of the raised seat leave tool access.
            translate([-cassette_width/2,-cassette_length/2,0])
                cube([cassette_width,cassette_length,4]);
            intersection() {
                translate([-3.65,-3.55,3.94]) cube([7.3,10.65,8.06]);
                pitch_plane(angle) translate([-5,-10,-9]) cube([10,20,9]);
            }
            pitch_plane(angle) {
                // Collar peg and shoulder fence datums leave the chip end open.
                for (x=[-2.92,2.22])
                    translate([x,-1.45,-0.06]) cube([0.70,1.6,0.72]);
            }
        }
        pitch_plane(angle) translate([0,3.97,-3.6]) cylinder(d=pin_bore,h=4.5);
        // Thumb scallop at the loading end.
        translate([0,-26,3.05]) cylinder(d=8,h=2);
    }
}

module ring(in_front=false) {
    limit = in_front ? -34 : 0.6;
    difference() {
        intersection() {
            union() {
                cylinder(d=65,h=12);
                for (x=[-32,32]) translate([x-6,-10,0]) cube([12,20,12]);
            }
            translate([-39,limit,-eps]) cube([78,33.4,13]);
        }
        translate([0,0,-eps]) cylinder(d=clear_aperture,h=13);
        translate([0,0,2.25]) cylinder(d=lens_bore,h=10);
        for (x=[-32,32]) across_y(x,-11,6,4.5,22);
    }
}
module rib(x) {
    // Slopes rise toward the tower so the forearm prints on its base.
    hull() {
        translate([x,25,0]) cube([6,4,12]);
        translate([x,58,0]) cube([6,9,83]);
    }
}
module carriage() {
    difference() {
        union() {
            ring();
            translate([-20,23,0]) cube([40,46,12]);
            translate([-25,58,0]) cube([50,11,83]);
            rib(-19);
            rib(13);
        }
        // Open access above the shelf to the four T-nut bolts.
        for (x=[-10,10],z=[32,68]) {
            across_y(x,55,z,5.5,15);
            across_y(x,45,z,11.6,14);
        }
    }
}
module preview() {
    color("#38495e") base();
    color("#8091a3") translate([-20,69,12]) cube([40,20,500]);
    color("#3b7789") translate([0,0,188]) carriage();
    color("#4a9fac") translate([0,0,188]) ring(true);
    color("#22262b") translate([0,0,190.25]) cylinder(d=48,h=98.5);
    color("#58616d") translate([-17,-16,288.75]) cube([34,32,41]);
    color("#38788a") translate([0,0,12]) dock();
    color("#e3a26e") translate([0,0,17]) cassette(chip_plane_compensation);
}
if (part=="base") base();
else if (part=="dock") dock();
else if (part=="cassette") cassette(chip_plane_compensation);
else if (part=="carriage") carriage();
else if (part=="cap") ring(true);
else if (part=="gauge") intersection() {
    ring();
    translate([-40,-35,0]) cube([80,70,5.5]);
}
else if (part=="assembly") preview();
else assert(false,"Unknown part");
