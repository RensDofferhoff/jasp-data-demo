import QtQuick
import QtQuick.Layouts
import JASP
import JASP.Controls

Form
{
	id: form
	info: qsTr("Demonstrates NEO custom plot recipes: resizable SVG + PNG recipes with JSON args, Arrow data sidecars, custom Plot Editor parameters, and resize opt-out.")

	Group
	{
		title: qsTr("Simulated Data")
		IntegerField
		{
			name:			"nPoints"
			label:			qsTr("Points (N)")
			defaultValue:	600
			min:			50
			max:			20000
		}
		DoubleField
		{
			name:			"correlation"
			label:			qsTr("Target correlation (r)")
			defaultValue:	0.65
			min:			-0.95
			max:			0.95
			negativeValues:	true
		}
		IntegerField
		{
			name:			"seed"
			label:			qsTr("Random seed")
			defaultValue:	42
			min:			0
			max:			2147483647
		}
	}

	Group
	{
		title: qsTr("Custom Plot Recipes")
		CheckBox
		{
			name:		"showPathDiagram"
			label:		qsTr("Mediation path diagram (resizable SVG + params)")
			checked:	true
		}
		CheckBox
		{
			name:		"showDensityHeatmap"
			label:		qsTr("Bivariate density heatmap (resizable PNG + Arrow sidecar)")
			checked:	true
		}
		CheckBox
		{
			name:		"showFixedBadge"
			label:		qsTr("Summary badge (resizable = false opt-out)")
			checked:	true
		}
	}
}
