package main

import (
	"image"
	"image/color"
	"image/png"
	"io"
	"math"
)

// Trace an orthographic ray through the top plane and both outside faces.
// A ray entering the bore hits either its cylindrical wall or the background.
func render(w io.Writer, d float64) error {
	const width, height = 960, 600
	im := image.NewRGBA(image.Rect(0, 0, width, height))
	sn, cs := math.Sincos(.53)
	up, depth := math.Sincos(.82)
	radius := d / 2
	shade := func(u, v float64) (float64, float64, float64) {
		u = -u
		var x, y float64
		back := func() (float64, float64, float64) {
			dy := (v - 6*depth) / up
			dx := math.Max(0, math.Abs(u*cs-dy*sn)-39)
			dy = math.Max(0, math.Abs(u*sn+dy*cs)-24)
			a := .17 * math.Exp(-(dx*dx+dy*dy)/9)
			return 240 - 172*a, 246 - 152*a, 250 - 140*a
		}
		x = cs*u - sn*(v+3*depth)/up
		y = sn*u + cs*(v+3*depth)/up
		if math.Abs(x) <= 40 && math.Abs(y) <= 25 {
			r := math.Hypot(x, y)
			if r < radius {
				// At the bottom the projected ray has travelled 6*cot(elevation).
				t := -sn*x + cs*y
				edge := math.Sqrt(math.Max(0, radius*radius-u*u))
				if t+edge < 6*depth/up {
					l := edge/radius*.55 + u/radius*.25
					return 15 + 10*l, 55 + 38*l, 69 + 40*l
				}
				return back()
			}
			a := .5 + .006*x + .008*y
			if math.Min(math.Min(40-math.Abs(x), 25-math.Abs(y)), r-radius) < .15 {
				return 35, 123, 128
			}
			return 44 + 81*a, 170 + 52*a, 167 + 40*a
		}
		tx, ty := (-40-x)/sn, (y-25)/cs
		t := math.Max(tx, ty)
		if t >= 0 && t <= 6*depth/up && x+t*sn <= 40 && y-t*cs >= -25 {
			if tx > ty {
				return 22, 96, 113
			}
			return 28, 126, 133
		}
		return back()
	}
	for py := 0; py < height; py++ {
		for px := 0; px < width; px++ {
			var r, g, b float64
			for _, dx := range []float64{.25, .75} {
				for _, dy := range []float64{.25, .75} {
					a, h, c := shade((float64(px)+dx-width/2)/8.45, (float64(py)+dy-height/2)/8.45)
					r += a
					g += h
					b += c
				}
			}
			im.SetRGBA(px, py, color.RGBA{uint8(r / 4), uint8(g / 4), uint8(b / 4), 255})
		}
	}
	return png.Encode(w, im)
}
